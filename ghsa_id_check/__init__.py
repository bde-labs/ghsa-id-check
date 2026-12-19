import re

_ALLOWED = frozenset(b'-23456789AGHScfghjmpqrvwx')
_PATTERN = re.compile(rb'GHSA(-[23456789cfghjmpqrvwx]{4}){3}')


def evaluate(data: bytes) -> str:
    if len(data) > 64:
        return 'error too-large\n'
    if data.endswith(b'\n'):
        data = data[:-1]
    if any(byte not in _ALLOWED for byte in data):
        return 'error bad-char\n'
    if not _PATTERN.fullmatch(data):
        return 'error bad-shape\n'
    return 'ghsa ' + data.decode('ascii') + '\n'
