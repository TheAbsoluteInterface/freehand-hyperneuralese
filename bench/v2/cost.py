"""Reprice complete session counters at illustrative USD per million tokens."""
import argparse
import json
from math import isfinite
from pathlib import Path

from bench.v2.live import REPAIRS, TASKS
from hn.meter import compare

SAMPLES = Path(__file__).with_name('sessions.jsonl')


def read(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    expected = {(task, pair, arm) for tasks, n in [(TASKS, 2), (REPAIRS, 1)] for task in tasks
                for pair in range(1, n+1) for arm in ('before', 'after')}
    if len(rows) != len(expected) or {(r['task'], r['pair'], r['arm']) for r in rows} != expected:
        raise ValueError('missing, repeated or unexpected sessions')
    return rows


def price(rows, ordinary, cached, output):
    if not all(isfinite(x) and x >= 0 for x in (ordinary, cached, output)):
        raise ValueError('rates must be finite and nonnegative')
    if not rows:
        raise ValueError('no measured sessions')
    t = compare(rows)
    t['output'] = sum(r['output_tokens'] for r in rows)
    t['ordinary'] = t['tokens'] - t['cached'] - t['output']
    cost = (ordinary*t['ordinary'] + cached*t['cached'] + output*t['output']) / 1_000_000
    t['cost'] = cost / t['successes'] if t['successes'] else None
    return t


def report(rows, *rates):
    for family, tasks in [('tables', TASKS), ('repairs', REPAIRS)]:
        for task in [*tasks, family]:
            selected = [r for r in rows if r['task'] in tasks and task in (family, r['task'])]
            costs = []
            for arm in ('before', 'after'):
                t = price([r for r in selected if r['arm'] == arm], *rates)
                costs.append(t['cost'])
                usd = 'n/a' if t['cost'] is None else f"${t['cost']:.8f}"
                print(f"{task:8} {arm:6} {t['successes']}/{t['attempts']}  fresh {t['ordinary']:6} "
                      f"cached {t['cached']:6} out {t['output']:5} total {t['tokens']:6}  {usd}/verified")
            if costs[0] and costs[1] is not None:
                print(f'  estimated change: {costs[1]/costs[0]-1:+.1%}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=float, default=1.)
    parser.add_argument('--cached', type=float, default=.1)
    parser.add_argument('--output', type=float, default=5.)
    parser.add_argument('--samples', type=Path, default=SAMPLES)
    args = parser.parse_args()
    try:
        report(read(args.samples), args.input, args.cached, args.output)
    except ValueError as e:
        parser.error(str(e))
