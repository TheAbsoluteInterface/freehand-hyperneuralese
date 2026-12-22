#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp/new user"
unset FREEHAND_HOME PYTHONPATH HN_SCOPE
mkdir -p "$HOME"
printf '# existing Bash config' > "$HOME/.bashrc"
cp "$HOME/.bashrc" "$tmp/before"
mkdir "$tmp/plain"
printf '#!/bin/bash\nprintf "plain:%%s:%%s" "$1" "$2"\n' > "$tmp/plain/freehand"
chmod +x "$tmp/plain/freehand"
# A fresh user has no local bin on PATH; do not inherit a developer's install.
export PATH="$tmp/plain:$(dirname "$(command -v python3)"):/usr/bin:/bin"
ln -s freehand "$tmp/plain/hyperhand"
if python3 install.py; then exit 1; fi
test -L "$tmp/plain/hyperhand"
rm "$tmp/plain/hyperhand"
python3 install.py
if python3 install.py; then exit 1; fi
# Works before sourcing anything, even in a non-interactive shell.
PATH="$HOME/.local/bin:$PATH" /bin/sh -c 'hyperhand --hn-help' | grep -F 'hyperhand hn --help'
source "$HOME/.bashrc"
source "$HOME/.bashrc"
test "$(type -t hyperhand)" = file
test "$(type -t freehand)" = file
freehand-hyperneuralese --hn-help | grep -F 'Hyper Neuralese'
hyperhand rust --help | grep -F "Rust source"
hyperhand table --help | grep -F 'grouped sum'
hyperhand login --help >/dev/null
if hyperhand update > "$tmp/update.log" 2>&1; then exit 1; fi
grep -F 'python3 install.py --upgrade' "$tmp/update.log"
if python3 install.py --rollback --acknowledge-data-risk > "$tmp/no-fallback.log" 2>&1; then exit 1; fi
grep -F 'No software fallback' "$tmp/no-fallback.log"
hyperhand --help | grep -F 'Hyper Neuralese'
hyperhand -p /hn | grep -F '/hnfix'
hyperhand hn --help | grep group
hyperhand hn -h | grep 'meter'
hyperhand hn group --help | grep -F -- '--verify'
cmp <(hyperhand --hn-help) <(hyperhand -p /hn)
hyperhand dots --night > "$tmp/night"
test "$(wc -l < "$tmp/night")" = 18
test "$(freehand -p 'hello world')" = 'plain:-p:hello world'
root="$HOME/.local/share/freehand-hyperneuralese"
test -f "$root/profile/commands/hyper-neuralese.md"
hyperhand icons --set 2
cp "$root/selected-icon" "$tmp/selection"
# Restore a missing short link without recreating the environment or changing the profile.
rm "$HOME/.local/bin/hyperhand"
printf 'keep me' > "$root/profile/test-session"
python3 install.py --upgrade
python3 install.py --upgrade
cmp "$root/selected-icon" "$tmp/selection"
test "$(cat "$root/profile/test-session")" = 'keep me'
hyperhand --hn-help | grep -F 'hyperhand hn --help'

hyperhand icons --reset
(cd bench/fixtures/stream/project && echo 'Fix the line reader' | hyperhand hn brief --run -- stream | grep -q 'stream/')
(cd "$tmp" && printf 'store,price,qty\nA,1.005,1\nA,2.50,2\n' > ledger.csv &&
 hyperhand hn group ledger.csv store report.csv --sum 'total=price*qty' --round 2 half-even --verify && grep -q '6.00' report.csv)
test "$(cat "$root/selected-icon")" = 'night:1'
release=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["active"])' "$root/.release-state.json")
"$root/$release/venv/bin/python" -B -m unittest discover -s tests -q
"$root/$release/venv/bin/python" -IB tests/artist_checks.py
hyperhand -p /menial | grep -F 'Menial off'
hyperhand -p '/menial true' | grep -F 'Menial on'
hyperhand -p '/menial false' | grep -F 'Menial off'
hyperhand -p '/pen true' | grep -F 'pen-setup'
hyperhand pen-setup --help | grep -F 'Qwen'
for worker in hh-pen hh-menial; do
  test -x "$root/bin/$worker"
  if echo test | "$root/bin/$worker" test; then exit 1; fi
done
python3 install.py --uninstall
cmp "$HOME/.bashrc" "$tmp/before"
test ! -e "$root"
test ! -e "$HOME/.local/bin/freehand-hyperneuralese"
test ! -L "$HOME/.local/bin/hyperhand"
test -f "$root.saved/profile/AGENTS.md"
echo 'Install, dispatch, preview and uninstall passed.'
