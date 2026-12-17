"""Stable dispatch protocol: hold a shared lock throughout each managed invocation."""
import fcntl
import json
import os
from os.path import dirname, isdir, islink, join, realpath
import stat
import sys

ROOT = dirname(realpath(__file__))


def active_release(root):
    state_file = join(root, '.release-state.json')
    if islink(state_file):
        raise ValueError('Managed release state must not be symlinked.')
    if not os.path.isfile(state_file):
        raise ValueError('Missing managed release state.')
    with open(state_file, encoding='utf-8') as stream:
        state = json.load(stream)
    name = state.get('active') if isinstance(state, dict) else None
    if not isinstance(state, dict) or state.get('schema') != 1 or not valid_release(name):
        raise ValueError('Invalid managed release state.')
    release = root if name == '.' else join(root, name)
    if islink(join(root, 'releases')) or islink(release) or not isdir(release):
        raise ValueError('Managed release is missing or is a symlink.')
    return release


def valid_release(name):
    return (name == '.' or isinstance(name, str) and name.startswith('releases/')
            and len(name.split('/')) == 2 and len(name.split('/')[1]) == 24
            and all(c in '0123456789abcdef' for c in name.split('/')[1]))


def main():
    fd = os.open(join(ROOT, '.run.lock'), os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
        raise ValueError('Invalid installation lock.')
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit('Hyperhand maintenance is in progress. Retry when it finishes.')
    release = active_release(ROOT)
    python = join(release, 'venv/bin/python')
    args = sys.argv[1:]
    if args in (['hn', '--help'], ['hn', '-h']) and release != ROOT:
        # The top-level parser is stdlib only. Keep execution of all operations in the venv.
        sys.path.insert(0, release)
        from hn.__main__ import main as local_help
        return local_help(args[1:])
    if (args[:1] in (['help'], ['--hn-help']) and release != ROOT
            and os.path.isfile(join(release, 'help.txt'))):
        # Static local help needs neither the UI nor a second interpreter.
        with open(join(release, 'help.txt'), encoding='utf-8') as help_file:
            sys.stdout.write(help_file.read())
        return
    if args[:1] in (['login'], ['logout']):
        command = [join(release, 'venv/bin/freehand'), *args]
    else:
        mode = args[0] if args else ''
        script = {'dots': 'gravity_dots.py', 'icons': 'icon_studies.py', 'hn': 'local.py'}.get(mode, 'launch.py')
        command = [python, '-IB', join(release, script), *(args[1:] if mode in ('dots', 'icons', 'hn') else args)]
    # exec preserves the lock, including for login, local tools, web and ACP commands.
    os.set_inheritable(fd, True)
    os.execv(command[0], command)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f'Cannot launch Hyperhand: {exc}. Check python3 install.py --status.')
