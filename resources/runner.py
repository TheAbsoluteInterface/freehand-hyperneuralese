"""Stable dispatch protocol: hold a shared lock throughout each managed invocation."""
import fcntl
import json
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parent


def active_release(root):
    state_file = root / '.release-state.json'
    if state_file.is_symlink():
        raise ValueError('Managed release state must not be symlinked.')
    if not state_file.exists():
        return root  # original flat 0.1.3 installation, retained during migration
    state = json.loads(state_file.read_text())
    name = state.get('active') if isinstance(state, dict) else None
    if not isinstance(state, dict) or state.get('schema') != 1 or not valid_release(name):
        raise ValueError('Invalid managed release state.')
    release = root if name == '.' else root / name
    if (root / 'releases').is_symlink() or release.is_symlink() or not release.is_dir():
        raise ValueError('Managed release is missing or is a symlink.')
    return release


def valid_release(name):
    return (name == '.' or isinstance(name, str) and name.startswith('releases/')
            and len(name.split('/')) == 2 and len(name.split('/')[1]) == 24
            and all(c in '0123456789abcdef' for c in name.split('/')[1]))


def main():
    fd = os.open(ROOT / '.run.lock', os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
        raise ValueError('Invalid installation lock.')
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit('Hyperhand maintenance is in progress. Retry when it finishes.')
    release = active_release(ROOT)
    python = str(release / 'venv/bin/python')
    args = sys.argv[1:]
    if args[:1] in (['login'], ['logout']):
        command = [str(release / 'venv/bin/freehand'), *args]
    else:
        mode = args[0] if args else ''
        script = {'dots': 'gravity_dots.py', 'icons': 'icon_studies.py', 'hn': 'local.py'}.get(mode, 'launch.py')
        command = [python, '-IB', str(release / script), *(args[1:] if mode in ('dots', 'icons', 'hn') else args)]
    # exec preserves the lock, including for login, local tools, web and ACP commands.
    os.set_inheritable(fd, True)
    os.execv(command[0], command)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f'Cannot launch Hyperhand: {exc}. Check python3 install.py --status.')
