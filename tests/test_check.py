import io
import json
import os
import random
import re
import stat
import subprocess
import sys
import unittest
from unittest import mock

from ghsa_id_check import evaluate
from ghsa_id_check.cli import main

CLEAN = b'GHSA-2222-2222-2222'
USAGE = 'usage: ghsa-id-check <file>\n'
HELP = 'ghsa-id-check: check one saved GHSA identifier\n' + USAGE
ALLOWED = b'-23456789AGHScfghjmpqrvwx'


class CheckTests(unittest.TestCase):
    def run_main(self, args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch('sys.stdout', out), mock.patch('sys.stderr', err):
            code = main(args)
        return code, out.getvalue(), err.getvalue()

    def test_help_short(self):
        self.assertEqual(self.run_main(['-h']), (0, HELP, ''))

    def test_help_long(self):
        self.assertEqual(self.run_main(['--help']), (0, HELP, ''))

    def test_help_not_sole(self):
        self.assertEqual(self.run_main(['-h', 'samples/clean.txt']), (2, '', USAGE))

    def test_zero_arguments(self):
        self.assertEqual(self.run_main([]), (2, '', USAGE))

    def test_two_arguments(self):
        self.assertEqual(self.run_main(['a', 'b']), (2, '', USAGE))

    def test_unknown_flag(self):
        self.assertEqual(self.run_main(['--verbose']), (2, '', USAGE))

    def test_dash_prefix_is_usage(self):
        self.assertEqual(self.run_main(['-file']), (2, '', USAGE))

    def test_single_dash_is_filename(self):
        with mock.patch('ghsa_id_check.cli.os.lstat', side_effect=FileNotFoundError):
            self.assertEqual(self.run_main(['-']), (1, 'error unreadable\n', ''))

    def test_usage_is_one_line_when_argument_has_newline(self):
        self.assertEqual(self.run_main(['-bad\nname']), (2, '', USAGE))

    def test_help_ignores_columns(self):
        for columns in ('40', '80'):
            with mock.patch.dict(os.environ, {'COLUMNS': columns}):
                self.assertEqual(self.run_main(['--help']), (0, HELP, ''))

    def test_missing_path(self):
        self.assertEqual(self.run_main(['samples/missing']), (1, 'error unreadable\n', ''))

    def test_directory(self):
        self.assertEqual(self.run_main(['samples']), (1, 'error unreadable\n', ''))

    def test_symlink(self):
        with mock.patch('ghsa_id_check.cli.os.lstat', return_value=mock.Mock(st_mode=stat.S_IFLNK)), mock.patch('builtins.open') as opener:
            self.assertEqual(self.run_main(['samples/clean.txt']), (1, 'symlink: samples/clean.txt\n', ''))
            opener.assert_not_called()

    def test_symlink_newline_stays_one_line(self):
        path = 'bad\nname'
        with mock.patch('ghsa_id_check.cli.os.lstat', return_value=mock.Mock(st_mode=stat.S_IFLNK)):
            self.assertEqual(self.run_main([path]), (1, 'symlink: ' + json.dumps(path)[1:-1] + '\n', ''))

    def test_permission_denied_is_unreadable(self):
        with mock.patch('ghsa_id_check.cli.os.lstat', return_value=mock.Mock(st_mode=stat.S_IFREG)), mock.patch('builtins.open', side_effect=PermissionError):
            self.assertEqual(self.run_main(['file']), (1, 'error unreadable\n', ''))

    def test_non_regular_is_unreadable(self):
        with mock.patch('ghsa_id_check.cli.os.lstat', return_value=mock.Mock(st_mode=stat.S_IFIFO)), mock.patch('builtins.open') as opener:
            self.assertEqual(self.run_main(['file']), (1, 'error unreadable\n', ''))
            opener.assert_not_called()

    def test_read_oserror_is_unreadable(self):
        source = mock.MagicMock()
        source.__enter__.return_value.read.side_effect = IsADirectoryError
        with mock.patch('ghsa_id_check.cli.os.lstat', return_value=mock.Mock(st_mode=stat.S_IFREG)), mock.patch('builtins.open', return_value=source):
            self.assertEqual(self.run_main(['file']), (1, 'error unreadable\n', ''))
            source.__enter__.return_value.read.assert_called_once_with(65)

    def assert_body(self, body, result):
        self.assertEqual(evaluate(body), result + '\n')

    def test_too_large_65(self): self.assert_body(b'A' * 65, 'error too-large')
    def test_sixty_four_A_is_bad_shape(self): self.assert_body(b'A' * 64, 'error bad-shape')
    def test_sixty_four_spaces_are_bad_char(self): self.assert_body(b' ' * 64, 'error bad-char')
    def test_sixty_five_spaces_are_too_large(self): self.assert_body(b' ' * 65, 'error too-large')
    def test_sixty_four_A_plus_lf_is_too_large(self): self.assert_body(b'A' * 64 + b'\n', 'error too-large')
    def test_trailing_lf_accepted(self): self.assert_body(CLEAN + b'\n', 'ghsa ' + CLEAN.decode())
    def test_no_lf_accepted(self): self.assert_body(CLEAN, 'ghsa ' + CLEAN.decode())
    def test_second_lf_is_bad_char(self): self.assert_body(CLEAN + b'\n\n', 'error bad-char')
    def test_crlf_is_bad_char(self): self.assert_body(CLEAN + b'\r\n', 'error bad-char')
    def test_leading_space_is_bad_char(self): self.assert_body(b' ' + CLEAN, 'error bad-char')

    def test_trailing_space_is_bad_char(self):
        for suffix in (b' ', b' \n'):
            self.assert_body(CLEAN + suffix, 'error bad-char')

    def test_wrapped_text_is_bad_char(self): self.assert_body(b'prefix ' + CLEAN + b' suffix', 'error bad-char')
    def test_empty_is_bad_shape(self): self.assert_body(b'', 'error bad-shape')
    def test_lone_lf_is_bad_shape(self): self.assert_body(b'\n', 'error bad-shape')
    def test_lower_prefix_is_bad_char(self): self.assert_body(b'ghsa-2222-2222-2222', 'error bad-char')
    def test_zero_in_group_is_bad_char(self): self.assert_body(b'GHSA-2220-2222-2222', 'error bad-char')
    def test_one_in_group_is_bad_char(self): self.assert_body(b'GHSA-2221-2222-2222', 'error bad-char')
    def test_lower_a_in_group_is_bad_char(self): self.assert_body(b'GHSA-222a-2222-2222', 'error bad-char')
    def test_upper_c_in_group_is_bad_char(self): self.assert_body(b'GHSA-222C-2222-2222', 'error bad-char')

    def test_missing_lowercase_are_bad_char(self):
        for byte in b'abdeiklnostuyz':
            self.assert_body(b'GHSA-222' + bytes([byte]) + b'-2222-2222', 'error bad-char')

    def test_unicode_digit_is_bad_char(self): self.assert_body(b'GHSA-222\xd9\xa1-2222-2222', 'error bad-char')
    def test_high_byte_is_bad_char(self): self.assert_body(b'GHSA-222\x80', 'error bad-char')
    def test_nul_is_bad_char(self): self.assert_body(CLEAN + b'\0', 'error bad-char')
    def test_bad_char_beats_shape(self): self.assert_body(b'GHSA-2220', 'error bad-char')
    def test_short_group_is_bad_shape(self): self.assert_body(b'GHSA-222-2222-2222', 'error bad-shape')
    def test_long_group_is_bad_shape(self): self.assert_body(b'GHSA-22222-2222-2222', 'error bad-shape')
    def test_two_groups_is_bad_shape(self): self.assert_body(b'GHSA-2222-2222', 'error bad-shape')
    def test_four_groups_is_bad_shape(self): self.assert_body(b'GHSA-2222-2222-2222-2222', 'error bad-shape')

    def test_prefix_letter_in_group_is_bad_shape(self):
        for byte in b'AGHS':
            self.assert_body(b'GHSA-222' + bytes([byte]) + b'-2222-2222', 'error bad-shape')

    def test_group_letter_g_passes(self): self.assert_body(b'GHSA-222g-2222-2222', 'ghsa GHSA-222g-2222-2222')
    def test_swapped_prefix_is_bad_shape(self): self.assert_body(b'AGHS-2222-2222-2222', 'error bad-shape')
    def test_missing_hyphen_is_bad_shape(self): self.assert_body(b'GHSA2222-2222-2222', 'error bad-shape')
    def test_digit_groups_only_is_bad_shape(self): self.assert_body(b'2222-2222-2222-2222', 'error bad-shape')
    def test_clean_digits(self): self.assert_body(CLEAN, 'ghsa ' + CLEAN.decode())
    def test_clean_letters(self): self.assert_body(b'GHSA-cfgh-jmpq-rvwx', 'ghsa GHSA-cfgh-jmpq-rvwx')
    def test_clean_mixed(self): self.assert_body(b'GHSA-2345-cfgh-jmpq', 'ghsa GHSA-2345-cfgh-jmpq')

    def test_each_printed_character(self):
        for byte in b'23456789cfghjmpqrvwx':
            group = bytes([byte]) * 4
            body = b'GHSA-' + b'-'.join([group] * 3)
            self.assert_body(body, 'ghsa ' + body.decode())

    def subprocess_check(self, module, path, code, output):
        result = subprocess.run([sys.executable, '-B', '-m', module, path], capture_output=True, check=False)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (code, output, b''))

    def test_subprocess_package_clean(self): self.subprocess_check('ghsa_id_check', 'samples/clean.txt', 0, b'ghsa ' + CLEAN + b'\n')
    def test_subprocess_cli_clean(self): self.subprocess_check('ghsa_id_check.cli', 'samples/clean.txt', 0, b'ghsa ' + CLEAN + b'\n')
    def test_subprocess_package_failing(self): self.subprocess_check('ghsa_id_check', 'samples/failing.txt', 1, b'error bad-char\n')
    def test_subprocess_cli_failing(self): self.subprocess_check('ghsa_id_check.cli', 'samples/failing.txt', 1, b'error bad-char\n')

    def test_main_module_guard(self):
        for module in ('ghsa_id_check', 'ghsa_id_check.cli'):
            self.subprocess_check(module, '--help', 0, HELP.encode())

    def oracle(self, body):
        if len(body) > 64:
            return 'error too-large\n'
        if body.endswith(b'\n'):
            body = body[:-1]
        if any(byte not in ALLOWED for byte in body):
            return 'error bad-char\n'
        if re.fullmatch(rb'GHSA(-[23456789cfghjmpqrvwx]{4}){3}', body) is None:
            return 'error bad-shape\n'
        return 'ghsa ' + body.decode('ascii') + '\n'

    def test_seeded_fuzz(self):
        rng = random.Random(3600)
        for _ in range(4000):
            body = bytes(rng.randrange(256) for _ in range(rng.randrange(0, 70)))
            result = evaluate(body)
            self.assertEqual(result, self.oracle(body))
            self.assertEqual(result.count('\n'), 1)

    def test_allowlist_fuzz(self):
        rng = random.Random(3600)
        for index in range(4000):
            body = bytes(rng.choice(ALLOWED) for _ in range(rng.randrange(0, 40)))
            if index % 2 == 0:
                body += b'\n'
            result = evaluate(body)
            self.assertEqual(result, self.oracle(body))
            self.assertEqual(result.count('\n'), 1)

    def test_sixty_three_A_plus_lf_is_bad_shape(self): self.assert_body(b'A' * 63 + b'\n', 'error bad-shape')
