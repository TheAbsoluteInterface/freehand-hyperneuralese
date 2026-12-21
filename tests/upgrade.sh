#!/bin/bash
# Install the exact old checkout, then upgrade it with this checkout. Never use a real profile.
set -euo pipefail
cd "$(dirname "$0")/.."
source_dir=$PWD
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp/test user"
unset FREEHAND_HOME FREEHAND_SESSION PYTHONPATH HN_SCOPE
mkdir -p "$HOME" "$tmp/legacy"
printf '# original Bash configuration\n' > "$HOME/.bashrc"
cp "$HOME/.bashrc" "$tmp/bashrc.before"
# Full history is required; no fetch, checkout mutation, SSH credentials or remote writes.
git -c safe.directory="$source_dir" archive 1f371db16d8e3121c5c0d12dfd794266dbae1af9 \
    install.py adapter hn resources LICENSE | tar -x -C "$tmp/legacy"
python3 "$tmp/legacy/install.py"
export PATH="$HOME/.local/bin:$PATH"
root="$HOME/.local/share/freehand-hyperneuralese"
test "$(hyperhand --version)" = 'freehand 0.1.3'
hyperhand icons --set 2
export FREEHAND_HOME="$root/profile"
"$root/venv/bin/python" -IB tests/persistence.py create
unset FREEHAND_HOME
printf 'synthetic credential sentinel; never a real credential' > "$HOME/.credential-sentinel"
# A legacy process has no shared lock; /proc must still protect it.
"$root/venv/bin/python" -IB -c 'import time; time.sleep(60)' "$root/launch.py" &
legacy_pid=$!
if python3 install.py --upgrade > "$tmp/active.log" 2>&1; then kill "$legacy_pid"; exit 1; fi
grep -F 'Close all Hyperhand' "$tmp/active.log"
kill "$legacy_pid"; wait "$legacy_pid" 2>/dev/null || true
# Preserve an exact digest of all profile files, not only a sentinel.
profile_digest() {
    python3 -B - "$root/profile" <<'PY'
import hashlib,sys
from pathlib import Path
root=Path(sys.argv[1]); h=hashlib.sha256()
for p in sorted(root.rglob('*')):
    if p.is_file(): h.update(str(p.relative_to(root)).encode()); h.update(p.read_bytes())
print(h.hexdigest())
PY
}
before=$(profile_digest)
python3 install.py --upgrade
test "$(hyperhand --version)" = 'freehand 0.1.6'
test "$(profile_digest)" = "$before"
test "$(cat "$root/selected-icon")" = 2
release=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["active"])' "$root/.release-state.json")
backup=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["backup"])' "$root/.release-state.json")
test -d "$root/venv" # old software is still available at its original absolute location
cmp "$root/profile/config.json" "$root/$backup/profile/config.json"
FREEHAND_HOME="$root/profile" "$root/$release/venv/bin/python" -IB tests/persistence.py check
python3 install.py --status | grep -F "$backup"
state_before=$(cat "$root/.release-state.json")
python3 install.py --upgrade
test "$(cat "$root/.release-state.json")" = "$state_before"
# A retained profile snapshot must not be restored on software rollback.
FREEHAND_HOME="$root/profile" "$root/$release/venv/bin/python" -IB tests/persistence.py append
newer=$(profile_digest)
if python3 install.py --rollback > "$tmp/rollback.log" 2>&1; then exit 1; fi
grep -F -- '--acknowledge-data-risk' "$tmp/rollback.log"
python3 install.py --rollback --acknowledge-data-risk
test "$(hyperhand --version)" = 'freehand 0.1.3'
test "$(profile_digest)" = "$newer"
FREEHAND_HOME="$root/profile" "$root/venv/bin/python" -IB tests/persistence.py check-new
# Reapply the tested target, then prove that managed invocations retain the lock through exec.
python3 install.py --upgrade
python3 -B - "$root" <<'PY'
import os,subprocess,sys,time
from pathlib import Path
root=Path(sys.argv[1]); code=root/'lock-probe.py'
code.write_text('import time; from pathlib import Path; Path(__file__).with_suffix(".ready").touch(); time.sleep(60)')
# Invoke the real runner with a tiny long-running local tool in a disposable copy of its dispatch tree.
probe=root/'probe'; probe.mkdir(); (probe/'venv/bin').mkdir(parents=True)
(probe/'venv/bin/python').symlink_to(sys.executable)
(probe/'local.py').write_bytes(code.read_bytes())
(probe/'.release-state.json').write_text('{"schema":1,"active":"."}')
(probe/'runner.py').write_bytes((root/'runner.py').read_bytes())
process=subprocess.Popen([sys.executable,'-IB',str(probe/'runner.py'),'hn'])
try:
    for _ in range(100):
        if (probe/'local.ready').exists(): break
        time.sleep(.05)
    assert (probe/'local.ready').exists(), 'Runtime probe failed to start'
    import fcntl
    with (probe/'.run.lock').open('r+') as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: pass
        else: raise AssertionError('Runtime lock was lost across exec')
finally:
    process.terminate(); process.wait(timeout=5)
PY
# A later adapter revision keeps only the current and previous release, retiring the legacy venv.
mkdir "$tmp/revision"
cp -r install.py adapter hn resources LICENSE "$tmp/revision/"
printf '\n# Synthetic next adapter revision for retirement coverage.\n' >> "$tmp/revision/adapter/launch.py"
python3 "$tmp/revision/install.py" --upgrade
test ! -e "$root/venv"
test "$(find "$root/releases" -mindepth 1 -maxdepth 1 -type d | wc -l)" = 2
test "$(find "$root/recovery" -mindepth 1 -maxdepth 1 -type d | wc -l)" = 1
python3 "$tmp/revision/install.py" --rollback --acknowledge-data-risk
test "$(hyperhand --version)" = 'freehand 0.1.6'
# No original shell file or synthetic credential was overwritten.
test "$(cat "$HOME/.credential-sentinel")" = 'synthetic credential sentinel; never a real credential'
python3 "$tmp/revision/install.py" --uninstall
cmp "$HOME/.bashrc" "$tmp/bashrc.before"
test -f "$root.saved/profile/fixture-id"
test -d "$root.saved/recovery"
echo 'Legacy upgrade, persistence round-trip, rollback and runtime locking passed.'
