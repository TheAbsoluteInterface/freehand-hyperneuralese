"""Interleave four offline CLI commands on two isolated, trusted installations."""
import argparse
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
COMMANDS = (('--version',), ('--hn-help',), ('hn', '--help'), ('-p', '/hn'))


def launch(home, args):
    command = home / '.local/bin/hyperhand'
    env = {'HOME': str(home), 'PATH': os.defpath, 'LANG': 'C.UTF-8', 'TERM': 'dumb'}
    start = time.perf_counter_ns()
    output = subprocess.check_output([command, *args], cwd=home, env=env, timeout=20)
    return (time.perf_counter_ns() - start) / 1e6, output


def compare(homes, samples):
    records = {}
    for args in COMMANDS:
        runs = [[], []]
        for i in range(samples + 2):
            out = {}
            for arm in ((0, 1) if i % 2 == 0 else (1, 0)):
                ms, out[arm] = launch(homes[arm], args)
                if i >= 2:
                    runs[arm].append(round(ms, 4))
            if args == ('hn', '--help'):
                # Top-level layout changed; require every old operation and its description.
                from hn.__main__ import COMMANDS as operations
                for text in out.values():
                    words = ' '.join(text.decode().split())
                    if any(f'{op} {summary}' not in words for op, summary in operations.items()):
                        raise ValueError('incomplete local command list')
            elif not out[0] or out[0] != out[1]:
                raise ValueError(f'{args}: output mismatch')
        a, b = map(statistics.median, runs)
        label = ' '.join(args)
        print(f'{label}: {a:.2f} → {b:.2f} ms ({b/a-1:+.1%})', flush=True)
        records[label] = dict(before_ms=runs[0], after_ms=runs[1])
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path, help='trusted reference checkout (both installers run)')
    parser.add_argument('--samples', type=int, default=30)
    parser.add_argument('--output', type=Path, help='save raw timing samples as JSON')
    args = parser.parse_args()
    if args.samples < 2:
        parser.error('at least two samples required')
    with tempfile.TemporaryDirectory() as tmp:
        homes = [Path(tmp) / arm for arm in ('before', 'after')]
        for home, tree in zip(homes, [args.baseline, ROOT]):
            home.mkdir()
            env = dict(HOME=str(home), LANG='C.UTF-8', PATH=os.defpath,
                       PIP_CACHE_DIR=os.getenv('PIP_CACHE_DIR', str(Path(tmp) / 'cache')))
            subprocess.run(['python3', str(tree.resolve() / 'install.py')], cwd=home,
                           env=env, check=True, stdout=subprocess.DEVNULL)
        data = compare(homes, args.samples)
    if args.output:
        args.output.write_text(json.dumps(dict(python=platform.python_version(),
                               system=platform.system(), arch=platform.machine(),
                               warmups=2, timings=data), indent=2) + '\n')


if __name__ == '__main__':
    main()
