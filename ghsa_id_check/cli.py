import json
import os
import stat
import sys

from . import evaluate

_USAGE = 'usage: ghsa-id-check <file>\n'
_HELP = 'ghsa-id-check: check one saved GHSA identifier\n' + _USAGE


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) == 1 and argv[0] in ('-h', '--help'):
        sys.stdout.write(_HELP)
        return 0
    if len(argv) != 1 or (argv[0].startswith('-') and argv[0] != '-'):
        sys.stderr.write(_USAGE)
        return 2
    path = argv[0]
    try:
        mode = os.lstat(path).st_mode
        if stat.S_ISLNK(mode):
            sys.stdout.write('symlink: ' + json.dumps(path)[1:-1] + '\n')
            return 1
        if not stat.S_ISREG(mode):
            sys.stdout.write('error unreadable\n')
            return 1
        with open(path, 'rb') as source:
            data = source.read(65)
    except OSError:
        sys.stdout.write('error unreadable\n')
        return 1
    result = evaluate(data)
    sys.stdout.write(result)
    return 0 if result.startswith('ghsa ') else 1


if __name__ == '__main__':
    sys.exit(main())
