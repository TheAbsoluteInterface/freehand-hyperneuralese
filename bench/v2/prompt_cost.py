"""Offline comparison of model-bound text, not provider usage. Run only against trusted trees."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / 'bench/fixtures'


def collect(tree, target):
    # Load a single revision in a fresh interpreter. Use the same fixtures for every revision.
    sys.path[:0] = [str(tree / 'adapter'), str(tree), str(ROOT)]
    import launch
    from hn.debug import brief
    from bench.v2 import ledger, returns
    if launch.optimize('ordinary message') != 'ordinary message':
        raise ValueError('unrelated text changed')
    result = {}
    for name, task in [('ledger', ledger.TASK), ('returns', returns.TASK)]:
        prompt = launch.optimize(task)
        if not prompt.startswith(task) or '--verify' not in prompt or launch.optimize(prompt) != prompt:
            raise ValueError(f'{name}: missing, duplicated or destructive hint')
        result[name] = prompt
    for name, package in [('coding', 'taskplanner'), ('billing', 'billing'), ('stream', 'stream')]:
        src = FIXTURES / name
        task = (src / 'prompt.txt').read_text().strip()
        work = shutil.copytree(src / 'project', target / name, ignore=shutil.ignore_patterns('__pycache__'))
        os.chdir(work)
        # Keep the tool set identical across hosts.
        from unittest.mock import patch
        with patch('hn.debug.shutil.which', return_value=None):
            prompt = brief(task, ['README.md'], [package])
        if not prompt.startswith(task) or (work / 'README.md').read_text() not in prompt or package + '/' not in prompt:
            raise ValueError('missing task, documentation or source')
        result[name] = prompt
    # A stock adapter passes all notes through. Keep number of turns and values fixed.
    compact = getattr(launch, 'compact_usage', lambda text: text)
    for i in range(1, 11):
        note = (f'[harness] turn {i} | context {i*2000:,} / 272,000 tokens | total in {i*(i+1)*1000:,} '
                f'(cached {(i-1)*i*800:,}) out {i*200:,} | {i/2:.1f} min elapsed')
        result[f'usage-{i}'] = compact(note)
    return result


def measure(tree, encoding):
    with tempfile.TemporaryDirectory() as home:
        raw = subprocess.check_output([sys.executable, '-IB', str(Path(__file__).resolve()),
                                       '--collect', str(tree.resolve())], cwd=home,
                                      env={'PATH': os.defpath, 'HOME': home, 'LANG': 'C.UTF-8'})
    return {key: len(encoding.encode_ordinary(text)) for key, text in json.loads(raw).items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', nargs='?', type=Path)
    parser.add_argument('--collect', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.collect:
        print(json.dumps(collect(args.collect, Path.cwd())))
        return
    if not args.baseline:
        parser.error('supply the path to a trusted baseline checkout')
    import tiktoken  # optional; never installed into Hyperhand itself
    encoding = tiktoken.get_encoding('o200k_base')
    before, after = (measure(tree, encoding) for tree in (args.baseline, ROOT))
    print('o200k_base text only: baseline → checkout (not total API tokens)')
    for label, names in [('tables', ['ledger', 'returns']), ('repairs', ['coding', 'billing', 'stream']),
                         ('usage notes', [f'usage-{i}' for i in range(1, 11)])]:
        a, b = (sum(row[name] for name in names) for row in (before, after))
        print(f'{label}: {a} → {b} ({b/a-1:+.1%})')
        if label != 'usage notes':
            for name in names:
                print(f'  {name}: {before[name]} → {after[name]}')
    if any(after[k] >= before[k] for k in before):
        raise SystemExit('Not all examples got smaller. Review before claiming an improvement.')


if __name__ == '__main__':
    main()
