"""Install or maintain hyperhand for this user, without changing ordinary Freehand."""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import venv

SOURCE = Path(__file__).resolve().parent
HOME = Path.home()
ROOT = HOME / '.local/share/freehand-hyperneuralese'
COMMAND = HOME / '.local/bin/freehand-hyperneuralese'
SHORT = COMMAND.with_name('hyperhand')
RC = HOME / '.bashrc'
STAMP = ROOT / '.managed-v1'
STATE = ROOT / '.release-state.json'
HOOK = b'\n# Freehand Hyper Neuralese (managed)\n[[ ! -r "$HOME/.local/share/freehand-hyperneuralese/konsole.bash" ]] || source "$HOME/.local/share/freehand-hyperneuralese/konsole.bash"\n'
LEGACY_HOOK_HASH = '9ee304949ee8a76776a1c7579bb95ca2433fd401c583ae7112147bc26757abb8'

def source_module(name, path):
    # Resolve our own files explicitly, never an unrelated package named "adapter".
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FREEHAND_VERSION = source_module('compatibility', SOURCE / 'adapter/compatibility.py').FREEHAND_VERSION
dispatch = source_module('dispatch', SOURCE / 'resources/runner.py')


def patch_bash(remove=False):
    current = RC.read_bytes() if RC.exists() else b''
    if remove:
        if HOOK in current:
            RC.write_bytes(current.replace(HOOK, b''))
    elif HOOK not in current:
        if RC.exists() and not (ROOT / 'bashrc.before').exists():
            with (ROOT / 'bashrc.before').open('xb') as backup:
                backup.write(current)
        with RC.open('ab') as rc:
            rc.write(HOOK)


def check_name():
    other = shutil.which(SHORT.name)
    if os.path.lexists(SHORT) or other:
        raise SystemExit(f'Existing hyperhand found: {SHORT if os.path.lexists(SHORT) else other}. Nothing overwritten.')


def owned_link():
    return SHORT.is_symlink() and os.readlink(SHORT) == COMMAND.name


def managed():
    if (ROOT.is_symlink() or not ROOT.is_dir() or ROOT.stat().st_uid != os.getuid()
            or (ROOT / 'bin').is_symlink() or STAMP.is_symlink() or not STAMP.is_file() or COMMAND.is_symlink()
            or not COMMAND.is_file() or COMMAND.read_bytes() != STAMP.read_bytes()):
        raise SystemExit('Expected an unmodified installer-managed launcher. Nothing overwritten.')
    if not owned_link():
        check_name()


def atomic_write(path, content, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            name = tmp.name
            os.fchmod(tmp.fileno(), mode)
            tmp.write(content)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(name, path)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def write_state(state):
    atomic_write(STATE, (json.dumps(state, indent=2) + '\n').encode())


def read_state():
    if STATE.is_symlink():
        raise SystemExit('Release state must not be a symlink.')
    if not STATE.exists():
        if (ROOT / 'runner.py').exists() and COMMAND.read_bytes() == (SOURCE / 'resources/launcher').read_bytes():
            raise SystemExit('Missing managed release state. Check the installation before proceeding.')
        return {'schema': 1, 'active': '.', 'previous': None, 'backup': None}
    state = json.loads(STATE.read_text())
    if (not isinstance(state, dict) or state.get('schema') != 1 or not dispatch.valid_release(state.get('active'))
            or state.get('previous') is not None and not dispatch.valid_release(state['previous'])
            or state.get('previous') == state['active']
            or state.get('backup') is not None and not (isinstance(state['backup'], str) and
                re.fullmatch(r'recovery/before-upgrade-[a-zA-Z0-9_-]+', state['backup']))):
        raise SystemExit('Invalid managed release state. Nothing changed.')
    return state


def release_path(name):
    path = ROOT if name == '.' else ROOT / name
    if path.is_symlink() or not path.is_dir() or (ROOT / 'releases').is_symlink():
        raise SystemExit('Release directory missing or symlinked. Nothing changed.')
    return path


def legacy_processes():
    """Best-effort legacy discovery; unreadable metadata alone does not identify Hyperhand."""
    found = []
    prefix = os.fsencode(str(ROOT) + '/')
    profile = os.fsencode(str(ROOT / 'profile'))
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit() or int(proc.name) == os.getpid():
            continue
        try:
            if proc.stat().st_uid != os.getuid():
                continue
            try:
                args = (proc / 'cmdline').read_bytes().split(b'\0')
            except PermissionError:
                args = []
            if any(arg.startswith(prefix) for arg in args):
                # Attribution is sufficient: do not require access to this process's environment.
                found.append(proc.name)
                continue
            env = (proc / 'environ').read_bytes().split(b'\0')
            if (b'FREEHAND_HOME=' + profile in env
                    or any(arg.startswith(b'FREEHAND_SESSION=' + profile + b'/') for arg in env)):
                found.append(proc.name)
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            # Runners and other unrelated same-user processes can hide their environment.
            # A missing permission is not evidence that a process belongs to this installation.
            continue
    return found


@contextmanager
def maintenance():
    fd = os.open(ROOT / '.run.lock', os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
            raise SystemExit('Invalid installation lock.')
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('Hyperhand is running or maintenance is in progress. Close all instances and retry.')
        pids = legacy_processes()
        if pids:
            raise SystemExit('Close all Hyperhand instances before maintenance (PIDs: ' + ', '.join(pids) + ').')
        yield
    finally:
        os.close(fd)


def software_files():
    files = {p.name: p for p in (SOURCE / 'adapter').glob('*.py')}
    files.update({str(p.relative_to(SOURCE)): p for p in (SOURCE / 'hn').glob('*.py')})
    files['LICENSE'] = SOURCE / 'LICENSE'
    for name in ('help.txt', 'coding.md', 'table.md'):
        files[name] = SOURCE / 'adapter' / name
    return files


def target_manifest():
    files = software_files()
    hashes = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in sorted(files.items())}
    # Bootstrap changes also deserve an upgrade even when the adapter has not changed.
    bootstrap = {name: hashlib.sha256((SOURCE / 'resources' / name).read_bytes()).hexdigest()
                 for name in ('launcher', 'runner.py', 'hn', 'hh-pen', 'hh-menial', 'konsole.bash')}
    return {'freehand': FREEHAND_VERSION, 'python': list(sys.version_info[:2]),
            'files': hashes, 'bootstrap': bootstrap}


def release_id(manifest):
    return hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()[:24]


def verify_files(path, manifest):
    if (not isinstance(manifest, dict) or release_id(manifest) != path.name
            or not isinstance(manifest.get('files'), dict) or 'launch.py' not in manifest['files']
            or (path / 'manifest.json').is_symlink() or (path / 'hn').is_symlink()):
        raise SystemExit('Invalid release manifest. Nothing overwritten.')
    for name, digest in manifest['files'].items():
        if not re.fullmatch(r'(?:hn/)?[a-zA-Z0-9_]+\.py|LICENSE|help\.txt|coding\.md|table\.md', name):
            raise SystemExit('Invalid managed file name.')
        target = path / name
        if (target.is_symlink() or not target.is_file()
                or hashlib.sha256(target.read_bytes()).hexdigest() != digest):
            raise SystemExit(f'Managed software changed: {target}. Back it up before upgrading.')


def verify_release(path):
    manifest = path / 'manifest.json'
    if manifest.is_symlink():
        raise SystemExit('Symlinked release manifest.')
    verify_files(path, json.loads(manifest.read_text()))


def smoke(path):
    python = path / 'venv/bin/python'
    # Do not allow a compatibility check to read or migrate the real profile or sign-in store.
    with tempfile.TemporaryDirectory(prefix='hyperhand-check-') as temp:
        home = Path(temp)
        fake_root = home / 'app'
        fake_root.mkdir()
        for module in path.glob('*.py'):
            shutil.copyfile(module, fake_root / module.name)
        for name in ('help.txt', 'coding.md', 'table.md'):
            if (path / name).is_file():
                shutil.copyfile(path / name, fake_root / name)
        (fake_root / 'selected-icon').write_text('night:1\n')
        env = {k: v for k, v in os.environ.items()
               if k in ('PATH', 'LANG', 'LC_ALL', 'TERM', 'COLORTERM', 'NO_COLOR')}
        env.update(HOME=str(home), FREEHAND_HOME=str(home / 'signin'), PYTHONDONTWRITEBYTECODE='1')
        # launch --help runs configure(), checks the exact version and installs all patches without a model call.
        subprocess.run([python, '-IB', fake_root / 'launch.py', '--help'], env=env,
                       check=True, stdout=subprocess.DEVNULL)
        subprocess.run([python, '-Im', 'pip', 'check'], env=env, check=True, stdout=subprocess.DEVNULL)


def prepare_release(manifest, protected=()):
    name = 'releases/' + release_id(manifest)
    path = ROOT / name
    if (ROOT / 'releases').is_symlink() or path.is_symlink():
        raise SystemExit('Release storage must not be symlinked.')
    if path.exists():
        if (path / 'manifest.json').is_file() and not (path / 'manifest.json').is_symlink():
            actual = json.loads((path / 'manifest.json').read_text())
            if actual != manifest:
                raise SystemExit('Unexpected release manifest. Nothing overwritten.')
            verify_files(path, actual)
            smoke(path)
            return name
        if name in protected:
            raise SystemExit('Active or fallback release is incomplete. Nothing removed.')
        # Only resume a staging directory created for this exact fingerprint.
        marker = path / '.preparing'
        if marker.is_symlink() or not marker.is_file() or marker.read_text() != path.name:
            raise SystemExit('Unrecognized release directory. Nothing removed.')
        shutil.rmtree(path)
    path.mkdir(parents=True)
    try:
        (path / '.preparing').write_text(path.name)
        # Build at its final location: venv console scripts contain absolute shebangs.
        venv.create(path / 'venv', with_pip=True)
        subprocess.run([path / 'venv/bin/python', '-Im', 'pip', 'install', '--disable-pip-version-check',
                        f'freehand-ai=={FREEHAND_VERSION}'], check=True)
        for filename, source in software_files().items():
            target = path / filename
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        verify_files(path, manifest)
        smoke(path)
        atomic_write(path / 'manifest.json', json.dumps(manifest, indent=2).encode())
        (path / '.preparing').unlink()
    except BaseException:
        shutil.rmtree(path)
        raise
    return name


def bootstrap_files():
    result = {ROOT / 'runner.py': (SOURCE / 'resources/runner.py').read_bytes(),
              ROOT / 'bin/hn': (SOURCE / 'resources/hn').read_bytes()}
    for helper in ('hh-menial', 'hh-pen'):
        result[ROOT / 'bin' / helper] = (SOURCE / 'resources' / helper).read_bytes()
    hook = ROOT / 'konsole.bash'
    if (not hook.exists() or not hook.is_symlink() and hashlib.sha256(hook.read_bytes()).hexdigest()
            in (LEGACY_HOOK_HASH, hashlib.sha256((SOURCE / 'resources/konsole.bash').read_bytes()).hexdigest())):
        result[hook] = (SOURCE / 'resources/konsole.bash').read_bytes()
    # Publish the user-visible launcher last, after all of its dependencies exist.
    result[STAMP] = result[COMMAND] = (SOURCE / 'resources/launcher').read_bytes()
    return result


def committed(state):
    # An interrupt can arrive immediately after os.replace has committed the pointer.
    try:
        return STATE.exists() and json.loads(STATE.read_bytes()) == state
    except (OSError, ValueError):
        return False


def activate(state, *, fresh=False):
    """Replace bootstrap files under the lock, commit the software pair with ONE atomic state write."""
    before = {}
    linked = False
    try:
        for path, content in bootstrap_files().items():
            if path.is_symlink():
                raise SystemExit(f'Refusing to replace a symlink: {path}')
            if path == COMMAND and not fresh:
                if not path.is_file() or path.read_bytes() != before[STAMP][0]:
                    raise SystemExit('Launcher changed during preparation. Nothing overwritten.')
            if path == COMMAND and fresh:
                # Exclusive creation: another installer may have populated ~/.local/bin during pip.
                with path.open('xb') as launcher:
                    before[path] = None
                    launcher.write(content)
                    os.fchmod(launcher.fileno(), 0o700)
                continue
            before[path] = (path.read_bytes(), stat.S_IMODE(path.stat().st_mode)) if path.exists() else None
            atomic_write(path, content, 0o700 if path == COMMAND or path.parent == ROOT / 'bin' else 0o600)
        if not owned_link():
            SHORT.symlink_to(COMMAND.name)
            linked = True
        write_state(state)  # commit point; no fallible activation work follows
    except BaseException:
        if committed(state):
            raise
        for path, previous in reversed(list(before.items())):
            if previous is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write(path, *previous)
        if linked:
            SHORT.unlink()
        raise


def snapshot():
    recovery = ROOT / 'recovery'
    if recovery.is_symlink():
        raise SystemExit('Recovery storage must not be symlinked.')
    recovery.mkdir(exist_ok=True)
    path = Path(tempfile.mkdtemp(prefix='before-upgrade-', dir=recovery))
    try:
        profile = ROOT / 'profile'
        if profile.is_symlink():
            raise SystemExit('Profile is symlinked; back it up and resolve it before upgrading.')
        if profile.exists():
            shutil.copytree(profile, path / 'profile', symlinks=True)
        if (ROOT / 'selected-icon').is_symlink():
            raise SystemExit('Icon selection must not be a symlink.')
        if (ROOT / 'selected-icon').is_file():
            shutil.copyfile(ROOT / 'selected-icon', path / 'selected-icon')
        (path / '.managed-snapshot').write_text(path.name)
        return str(path.relative_to(ROOT))
    except BaseException:
        shutil.rmtree(path)
        raise


def prune(old, state):
    """Retire only the previous recorded fallback and snapshot, never scan by glob."""
    retired = old.get('previous')
    if retired and retired not in (state['active'], state['previous']):
        if retired == '.':
            legacy = ROOT / 'venv'
            if not legacy.is_symlink() and (legacy / 'pyvenv.cfg').is_file():
                shutil.rmtree(legacy)
        else:
            path = release_path(retired)
            verify_release(path)
            shutil.rmtree(path)
    backup = old.get('backup')
    if backup and backup != state['backup']:
        path = ROOT / backup
        marker = path / '.managed-snapshot'
        if (not path.parent.is_symlink() and not path.is_symlink() and not marker.is_symlink()
                and marker.is_file() and marker.read_text() == path.name):
            shutil.rmtree(path)


def finish():
    if str(SHORT.parent) not in os.get_exec_path():
        patch_bash()
        print('Open a new Bash tab or add ~/.local/bin to your shell PATH.')
    print('Run: hyperhand')
    print('Verify: hyperhand --version')
    print('First sign-in: hyperhand login')


def install():
    if os.path.lexists(COMMAND) or os.path.lexists(ROOT):
        raise SystemExit('Existing launcher or installation found. Nothing overwritten.')
    check_name()
    ROOT.mkdir(parents=True)
    state = None
    try:
        with maintenance():
            name = prepare_release(target_manifest())
            for src, dest in [('AGENTS.md', 'profile/AGENTS.md'),
                              ('hyper-neuralese.md', 'profile/commands/hyper-neuralese.md'),
                              ('hntable.md', 'profile/commands/hntable.md')]:
                target = ROOT / dest
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(SOURCE / 'resources' / src, target)
            (ROOT / 'selected-icon').write_text('night:1\n')
            COMMAND.parent.mkdir(parents=True, exist_ok=True)
            state = {'schema': 1, 'active': name, 'previous': None, 'backup': None}
            activate(state, fresh=True)
    except BaseException:
        if not state or not committed(state):
            shutil.rmtree(ROOT)
        raise
    finish()


def upgrade():
    managed()
    with maintenance():
        old = read_state()
        active = release_path(old['active'])
        manifest = target_manifest()
        target = 'releases/' + release_id(manifest)
        if old['active'] != '.':
            verify_release(active)
        smoke(active)  # the retained pair must itself pass an isolated compatibility check
        if old['active'] == target:
            if not owned_link():
                SHORT.symlink_to(COMMAND.name)
            print(f'Already current: Freehand {FREEHAND_VERSION} and its matching Hyperhand adapter.')
        else:
            installed = subprocess.check_output([active / 'venv/bin/python', '-IB', '-c',
                                                 'import freehand; print(freehand.__version__)'], text=True).strip()
            print(f'Bundled Freehand: {installed} → {FREEHAND_VERSION}; matching adapter will be activated.', flush=True)
            print('Profile and icon stay in place; a private pre-upgrade snapshot will be kept.\n'
                  'Software rollback does NOT restore data or guarantee downgrade compatibility.', flush=True)
            name = prepare_release(manifest, (old['active'], old.get('previous')))
            backup = state = None
            try:
                pids = legacy_processes()  # legacy launchers cannot participate in the lock
                if pids:
                    raise SystemExit('Hyperhand started during preparation. Close it and retry.')
                backup = snapshot()
                state = {'schema': 1, 'active': name, 'previous': old['active'], 'backup': backup}
                activate(state)
            except BaseException:
                if state and committed(state):
                    raise
                if name not in (old['active'], old.get('previous')):
                    shutil.rmtree(ROOT / name)
                if backup:
                    shutil.rmtree(ROOT / backup)
                raise
            try:
                prune(old, state)
            except (OSError, ValueError, SystemExit) as exc:
                print(f'Upgrade succeeded; retired-file cleanup needs attention: {exc}', file=sys.stderr)
            print(f'Upgrade complete: Freehand {FREEHAND_VERSION}. Snapshot: {ROOT / backup}')
            print('Recovery: python3 install.py --rollback --acknowledge-data-risk (software only).')
    finish()


def rollback(acknowledge=False):
    managed()
    if not acknowledge:
        raise SystemExit('Rollback changes software ONLY. Older Freehand may not read newer session data.\n'
                         'Back up the current profile first, then pass --acknowledge-data-risk.\n'
                         'No profile backup is restored automatically. Older software may also lack security fixes.')
    with maintenance():
        state = read_state()
        if not state.get('previous'):
            raise SystemExit('No software fallback is available.')
        previous = release_path(state['previous'])
        if state['previous'] != '.':
            verify_release(previous)
        # A legacy fallback keeps its original strict adapter/version pairing.
        smoke(previous)
        state['active'], state['previous'] = state['previous'], state['active']
        write_state(state)
        print('Software fallback activated. Profile and newer work were NOT restored or removed.')
        print('Run hyperhand --version; do not resume data the older version cannot safely read.')


def status():
    managed()
    state = read_state()
    print('Active software:', release_path(state['active']))
    print('Target Freehand:', FREEHAND_VERSION)
    print('Fallback:', state.get('previous') or 'none')
    print('Pre-upgrade snapshot:', ROOT / state['backup'] if state.get('backup') else 'none')
    print('Profile:', ROOT / 'profile')


def uninstall():
    managed()
    with maintenance():
        saved = ROOT.with_name(ROOT.name + '.saved')
        if saved.exists():
            raise SystemExit(f'Move {saved} elsewhere before uninstalling.')
        saved.mkdir()  # reserve the destination before touching PATH or launchers
        patch_bash(remove=True)
        if owned_link():
            SHORT.unlink()
        COMMAND.unlink(missing_ok=True)
        for name in ('profile', 'bashrc.before', 'selected-icon', 'recovery'):
            if (ROOT / name).exists():
                (ROOT / name).rename(saved / name)
        shutil.rmtree(ROOT)
        print('Removed. Kept profile, icon, Bash backup and recovery snapshots in', saved)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--uninstall', action='store_true', help='Remove managed software; save user data')
    mode.add_argument('--upgrade', action='store_true', help='Stage and verify the approved Freehand + adapter, then activate')
    mode.add_argument('--rollback', action='store_true', help='Switch to the retained software pair; never restore profile data')
    mode.add_argument('--status', action='store_true', help='Show active software, fallback and snapshot locations')
    parser.add_argument('--acknowledge-data-risk', action='store_true', help='Acknowledge software rollback may not support newer data')
    args = parser.parse_args()
    if sys.version_info < (3, 10) or not sys.platform.startswith('linux') or os.geteuid() == 0:
        parser.error('Use Linux and Python 3.10+ as a normal user, without sudo.')
    if args.acknowledge_data_risk and not args.rollback:
        parser.error('--acknowledge-data-risk requires --rollback')
    os.umask(0o077)
    try:
        if args.uninstall:
            uninstall()
        elif args.upgrade:
            upgrade()
        elif args.rollback:
            rollback(args.acknowledge_data_risk)
        elif args.status:
            status()
        else:
            install()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(f'Maintenance failed: {exc}. Check --status; no profile is restored automatically.')


if __name__ == '__main__':
    main()
