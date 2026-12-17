import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from adapter import table_plan as table
from bench.v2 import cost


class Plans(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / 'in.csv'
        self.source.write_text('store,n,price\nprivateA,3,1.005\nprivateB,-1,1.005\n')
        self.target = self.source.with_name('out.json')
        self.args = [str(self.source), str(self.target), 'sum by store', '--json']
        self.plan = dict(key='store', count='lines', sums={'total': ['n', 'price']}, integers=[],
                         round='half-even')

    def run_cli(self, answer, status='done', tools=0):
        from freehand.runtime.agent import Agent
        native = (Agent.tools, Agent.tool_bash)
        def send(prompt, cwd, settings, as_json):
            self.assertNotIn('privateA', prompt)
            self.assertIn('store', prompt)
            self.assertTrue(as_json)
            self.assertEqual(settings, {'max_turns': 1})
            self.assertEqual(Agent.tools.fget(None), [])
            self.assertIn('disabled', Agent.tool_bash(None, {}, 1))
            print(json.dumps(dict(type='result', status=status, usage=dict(tool_calls=tools, model_calls=1,
                                  input_tokens=709), summary=answer)))
        with redirect_stdout(io.StringIO()) as buf:
            rc = table.main(SimpleNamespace(run_print=send), self.args)
        self.assertEqual(native, (Agent.tools, Agent.tool_bash))
        event = json.loads(buf.getvalue())
        self.assertEqual(event['status'], 'done' if not rc else 'error')
        self.assertEqual(event['usage']['input_tokens'], 709)
        return rc

    def test_one_turn(self):
        self.assertEqual(self.run_cli(json.dumps(self.plan)), 0)
        self.assertEqual(json.loads(self.target.read_text()), [dict(store='privateA', lines=1, total='3.02'),
                                                              dict(store='privateB', lines=1, total='-1.00')])

    def test_no_fallback_or_publication(self):
        for update in [dict(sums={'store': ['price']}), dict(key='unknown'), dict(count='../oops'),
                       dict(path='file'), dict(integers=['total']), dict(sums={'t': ['n*price']})]:
            self.assertEqual(self.run_cli(json.dumps(self.plan | update)), 1)
        for invalid in ('{}', '{"key":"a","key":"b"}', 'not JSON'):
            self.assertEqual(self.run_cli(invalid), 1)
        self.assertEqual(self.run_cli(json.dumps(self.plan), tools=1), 1)
        self.assertEqual(self.run_cli(json.dumps(self.plan), status='error'), 1)
        self.assertFalse(self.target.exists())

    def test_changed_source_and_output_race(self):
        def finish():
            return table.finish(self.source, self.target, rows, digest, json.dumps(self.plan))
        rows, digest, _ = table.prepare(self.source, self.target, 'sum')
        self.source.write_text(self.source.read_text().replace('1.005', '1.0050'))
        with self.assertRaisesRegex(ValueError, 'source changed'):
            finish()
        self.assertFalse(self.target.exists())
        rows, digest, _ = table.prepare(self.source, self.target, 'sum')
        self.target.write_text('keep me')
        with self.assertRaises(FileExistsError):
            finish()
        self.assertEqual(self.target.read_text(), 'keep me')
        with patch.object(table, 'request') as request, redirect_stdout(io.StringIO()):
            self.assertEqual(table.main(None, self.args), 1)
            request.assert_not_called()

    def test_no_file_on_failed_recomputation(self):
        with patch.object(table.data, 'verify_group', side_effect=ValueError('wrong sum')):
            self.assertEqual(self.run_cli(json.dumps(self.plan)), 1)
        self.assertFalse(self.target.exists())


class Costs(unittest.TestCase):
    def test_failed_attempts_cost_money_and_cache_is_not_billed_twice(self):
        r = dict(done=True, verified=True, input_tokens=100, cached_tokens=40, output_tokens=10, retries=0)
        failed = r | {'verified': False}
        self.assertEqual(cost.price([failed, r], 1, .1, 5)['cost'], 228/1e6)
        self.assertIsNone(cost.price([failed], 1, .1, 5)['cost'])
        with self.assertRaises(ValueError):
            cost.price([r], 1, -1, 5)

    def test_all_published_pairs_match_calculator(self):
        samples = cost.read(cost.SAMPLES)
        html = (cost.SAMPLES.parents[2] / 'docs/index.html').read_text()
        for family in (cost.TASKS, cost.REPAIRS):
            counts = []
            for arm in ('before', 'after'):
                subset = [r for r in samples if r['task'] in family and r['arm'] == arm]
                t = cost.price(subset, 1, .1, 5)
                self.assertEqual(t['attempts'], t['successes'])
                self.assertIn(f"${t['cost']:.6f}", html)
                counts.append(','.join(str(t[k]) for k in ('ordinary', 'cached', 'output')))
            self.assertIn(f'data-before="{counts[0]}" data-after="{counts[1]}" data-passed="{len(subset)}"', html)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'partial.jsonl'
            path.write_text(json.dumps(samples[0]))
            with self.assertRaises(ValueError):
                cost.read(path)
