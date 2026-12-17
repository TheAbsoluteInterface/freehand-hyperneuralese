"""Opt-in live paired sessions. Trusted test installs only; consumes ChatGPT plan usage."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from bench.v2 import ledger, returns
from hn.meter import measure

TASKS = {'ledger': (ledger, 'sales.csv', 'totals.json', 67),
         'returns': (returns, 'returns.csv', 'net.csv', 9)}
REPAIRS = {'coding': 'taskplanner', 'billing': 'billing', 'stream': 'stream'}
FIXTURES = Path(__file__).resolve().parents[1] / 'fixtures'
MODEL = 'gpt-6.3-astra'
CONFIG = dict(model=MODEL, reasoning_effort='high', auth='chatgpt')


def prepare_repair(home, cwd, env, task, arm):
    fixture = FIXTURES / task
    shutil.copytree(fixture / 'project', cwd, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__'))
    brief = subprocess.check_output([home / '.local/bin/hyperhand', 'hn', 'brief', '--run',
                                     '--include', 'README.md', '--', REPAIRS[task]],
                                    cwd=cwd, env=env, input=(fixture / 'prompt.txt').read_text().strip(),
                                    text=True, timeout=40)
    return ['--json', '--effort', 'high' if arm == 'before' else 'low', '-p', brief.strip()]


def verify_repair(cwd, task):
    fixture = FIXTURES / task
    def tests(base):
        return {p.relative_to(base): p.read_bytes() for p in (base / 'tests').rglob('*')
                if p.is_file() and '__pycache__' not in p.parts}
    if tests(cwd) != tests(fixture / 'project'):
        return False
    for cmd in (['-m', 'unittest', 'discover', '-s', 'tests'], [fixture / 'verify.py', cwd]):
        result = subprocess.run(['python3', *cmd], cwd=cwd, timeout=30, capture_output=True,
                                env=dict(HOME=str(cwd.parent), PATH=os.defpath, LANG='C.UTF-8'))
        if result.returncode:
            return False
    return True


def trial(template, signin, task, arm):
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / 'home'
        shutil.copytree(template / '.local', home / '.local', symlinks=True)
        profile = home / '.local/share/freehand-hyperneuralese/profile'
        if (profile / 'sessions').exists() or (profile / 'config.json').exists():
            raise ValueError('use fresh test installations, not personal profiles')
        (profile / 'config.json').write_text(json.dumps(CONFIG))
        cwd = Path(tmp) / 'work'
        cwd.mkdir()
        env = dict(HOME=str(home), FREEHAND_HOME=str(signin), PATH=os.defpath, LANG='C.UTF-8', TERM='dumb')
        if task in REPAIRS:
            args = prepare_repair(home, cwd, env, task, arm)
        else:
            fixture, source, target, count = TASKS[task]
            fixture.generate(cwd)
            digest = sha256((cwd / source).read_bytes()).digest()
            args = (['--json', '-p'] if arm == 'before' else ['table', source, target, '--json']) + [fixture.TASK]
        start = time.monotonic()
        run = subprocess.run([home / '.local/bin/hyperhand', *args], env=env, cwd=cwd,
                             timeout=240, capture_output=True, text=True)
        seconds = round(time.monotonic() - start, 3)
        events = run.stdout.splitlines()
        if not events or not json.loads(events[-1]).get('usage', {}).get('model_calls'):
            raise RuntimeError('no usage counters; check sign-in, model and availability')
        result = json.loads(events[-1])
        if result.get('model') != MODEL or result['usage'].get('cache_write_tokens'):
            raise ValueError('model or pricing scope changed')
        summary = result.get('summary') or ''
        try:
            if task in REPAIRS:
                verified = not run.returncode and verify_repair(cwd, task)
            else:
                verified = bool(not run.returncode and target in summary and re.search(rf'\b{count}\b', summary)
                                and sha256((cwd / source).read_bytes()).digest() == digest and fixture.verify(cwd))
        except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
            verified = False
        row = measure(events, verified=verified)
        del row['tool_bytes']
        return dict(task=task, arm=arm, seconds=seconds, **row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installs', type=Path, help='parent of fresh before/ and after/ test homes')
    parser.add_argument('output', type=Path)
    parser.add_argument('--repairs', action='store_true', help='run six live repair sessions instead')
    parser.add_argument('--live', action='store_true', required=True, help='run live sessions (eight tables or six repairs)')
    args = parser.parse_args()
    with args.output.open('x') as out:
        orders = [('before', 'after'), ('after', 'before')]
        for i, task in enumerate(REPAIRS if args.repairs else TASKS):
            for pair, order in enumerate([orders[i % 2]] if args.repairs else orders, 1):
                for arm in order:
                    row = trial(args.installs / arm, Path.home() / '.freehand', task, arm)
                    line = json.dumps(dict(pair=pair, **row))
                    print(line, file=out, flush=True)
                    print(line, flush=True)


if __name__ == '__main__':
    main()
