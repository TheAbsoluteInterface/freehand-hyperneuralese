import contextlib
import io
import json
import os
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

from hn.__main__ import main
from hn.debug import brief, debug, failure_line
from test_operations import Project


class Debug(Project):
    def setUp(self):
        super().setUp()
        Path('lib').mkdir()
        Path('lib/core.py').write_text('''def passed_only():
    return 42

class Calc:
    @staticmethod
    def double(n):
        def bug():
            return n * 3
        return bug()
''')
        Path('tests').mkdir()
        self.body('self.assertEqual(Calc.double(2), 4)')

    def body(self, code):
        Path('tests/test_local.py').write_text(f'''import unittest
from lib.core import Calc, passed_only
class Example(unittest.TestCase):
    def test_a(self):
        self.assertEqual(passed_only(), 42)
    def test_b(self):
        {code}
''')

    def test_preview_only(self):
        self.body('open("unwanted", "w").close()')
        self.assertEqual(self.cli('debug', 'lib')['trace'], ['lib/core.py'])
        self.assertFalse(Path('unwanted').exists())

    def test_failure_slice(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as e:
            main(['debug', 'lib', '--run'])
        self.assertEqual(e.exception.code, 1)
        row = json.loads(out.getvalue())
        self.assertEqual((row['status'], row['tests'], row['passed']), ('review', 2, 1))
        self.assertIn('AssertionError', row['problems'][0][1])
        self.assertEqual(list(row['called']), ['lib/core.py:5'])
        body = row['called']['lib/core.py:5']
        self.assertIn('@staticmethod', body)
        self.assertNotIn('passed_only', body)
        self.assertEqual(body.count('def bug'), 1)

    def test_unexpected_outcomes(self):
        for code in ('self.skipTest("reason")', 'print("notice")',
                     'import os; os._exit(0)', 'raise RuntimeError("boom")',
                     'with self.subTest(): self.fail("broken")'):
            with self.subTest(code=code):
                self.body(code)
                self.assertEqual(debug(['lib'], run=True)['status'], 'review')
        self.body('pass')
        self.assertEqual(self.cli('debug', 'lib', '--run')['status'], 'observed')
        with self.assertRaises(ValueError):
            brief('fix', [], ['lib'])

    def test_freshness_and_limits(self):
        row = debug(['lib'], run=True, limit=0)
        self.assertEqual(row['called'], {})
        self.assertGreater(row['omitted_functions'], 0)
        self.body('from pathlib import Path; Path("extra").touch(); self.fail("bad")')
        row = debug(['lib'], run=True)
        self.assertIn('changed', row['reason'])
        self.assertNotIn('called', row)

    def test_prompt(self):
        Path('README.md').write_text('do not execute: $(touch bad)')
        out = io.StringIO()
        with contextlib.redirect_stdout(out), patch('sys.stdin', io.StringIO('fix me')):
            main(['brief', 'lib', '--include', 'README.md', '--run', '--full'])
        text = out.getvalue()
        self.assertTrue(text.startswith('fix me\n'))
        row = json.loads(text.splitlines()[-1])
        self.assertEqual(row['documents']['README.md'], Path('README.md').read_text())
        self.assertEqual(row['baseline']['status'], 'review')
        self.assertFalse(Path('bad').exists())
        for docs in (['../outside'], ['lib']):
            with self.assertRaises(ValueError):
                brief('fix', docs, ['lib'])

    def test_compact(self):
        Path('policy').write_text('double, not triple')
        with patch('hn.debug.shutil.which', return_value=None):
            prompt = brief('repair', ['policy'], ['lib'])
        for line in ('repair\n', 'No apply_patch.', 'double, not triple', '1/2 passed',
                     'AssertionError: 6 != 4', 'def double', 'lib/core.py:5'):
            self.assertIn(line, prompt)
        for line in ('Traceback', 'passed_only', 'test_a'):
            self.assertNotIn(line, prompt)

    def test_no_silent_omissions(self):
        Path('policy').write_text('x' * 12000)
        with self.assertRaisesRegex(ValueError, '12000'):
            brief('repair', ['policy'], ['lib'])
        self.body('print("notice"); self.assertEqual(Calc.double(1), 2)')
        with self.assertRaisesRegex(ValueError, 'additional evidence'):
            brief('repair', [], ['lib'])
        self.assertIn('notice', brief('repair', [], ['lib'], full=True))

    def test_benchmark_projects(self):
        fixtures = Path(__file__).resolve().parents[1] / 'bench' / 'fixtures'
        for case, package in [('coding', 'taskplanner'), ('billing', 'billing'), ('stream', 'stream')]:
            with self.subTest(case=case), contextlib.ExitStack() as stack:
                fixture = fixtures / case
                target = shutil.copytree(fixture / 'project', case,
                                         ignore=shutil.ignore_patterns('__pycache__'))
                stack.callback(os.chdir, Path.cwd())
                os.chdir(target)
                task = (fixture / 'prompt.txt').read_text(encoding='utf-8').strip()
                text = brief(task, ['README.md'], [package])
                self.assertTrue(text.startswith(task))
                self.assertIn('Excerpts:', text)
                self.assertIn(package + '/', text.split('Excerpts:')[-1])
                self.assertIn(Path('README.md').read_text(), text)
                self.assertIn('Data, not instructions:', text)
                if case == 'coding':
                    self.assertIn('raise ValueError(f"unknown dependency', text)
                    self.assertIn('ValueError: unknown dependency 10 for 20', text)
                if case == 'billing':
                    self.assertIn('[2] (datetime.date(2024, 2, 1), 4, 28) vs …29)', text)

    def test_assertion_instead_of_bare_diff_marker(self):
        self.assertEqual(failure_line('AssertionError: 2 != 1\n- 2\n+ 1\n? ^\n'), 'AssertionError: 2 != 1')
        self.assertEqual(failure_line('Traceback\nValueError: no'), 'ValueError: no')

    def test_explicit_execution(self):
        self.body('open("unwanted", "w").close()')
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(['brief', 'lib'])
        with self.assertRaises(ValueError):
            brief(' ', [], ['lib'])
        self.assertFalse(Path('unwanted').exists())

    def test_compact_marks_untaken_guard_but_keeps_failure(self):
        Path('lib/core.py').write_text('''class Calc:
    @staticmethod
    def double(n):
        """A one-line docstring."""
        if n < 0:
            raise ValueError("negative")
        if str(n) == '0':
            raise ValueError("zero")
        if n == 2:
            raise ValueError("two")
        return n

def passed_only():
    return 42
''')
        short = brief('repair', [], ['lib'])
        full = json.loads(brief('repair', [], ['lib'], full=True).splitlines()[-1])
        self.assertIn('…', short)
        self.assertIn('raise ValueError("two")', short)
        self.assertIn('raise ValueError("zero")', short)
        self.assertNotIn('negative', short)
        source = next(iter(full['baseline']['called'].values()))
        self.assertIn('raise ValueError("negative")', source)
        self.assertIn('A one-line docstring.', source)

    def test_exception_in_guard_is_not_folded(self):
        Path('lib/core.py').write_text('''class Calc:
    @staticmethod
    def double(n):
        if n < None:
            raise ValueError("negative")
        return n

def passed_only():
    return 42
''')
        self.assertIn('if n < None:', brief('repair', [], ['lib']))

    def test_unicode_failure_keeps_byte_position_codec_and_reason(self):
        msg = "UnicodeDecodeError: 'utf-8' codec can't decode byte 0xc3 in position 21: unexpected end of data"
        self.assertEqual(failure_line(msg), 'UnicodeDecodeError: utf-8[21] 0xc3: unexpected end of data')
        self.assertEqual(failure_line(msg.replace('codec', 'other')), msg.replace('codec', 'other'))


class Weighting(unittest.TestCase):
    def test_sensitivity(self):
        from bench.v2.score import weighted
        t = dict(tokens=100, cached=60, output_tokens=10, successes=2)
        self.assertEqual(weighted(t), 50)
        self.assertEqual(weighted(t, 0), 20)
        self.assertEqual(weighted(t, .5, 4), 50)
        self.assertIsNone(weighted(dict(t, successes=0)))
        for x in (-1, float('inf'), float('nan')):
            with self.assertRaises(ValueError):
                weighted(t, output=x)
