import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'adapter'))
import concentrate as chat


class Chat(unittest.TestCase):
    rust = 'Can you fix the bug in src/lib.rs?'
    table = 'Group sales.csv by store, sum price as total, round cents half-up and save to report.json'

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.native = Mock()
        self.fix = Mock()
        self.ui = SimpleNamespace(Interactive=SimpleNamespace(handle=self.native), COMMANDS={'/usage': ''})
        chat.install(self.ui, 'home', self.fix)
        self.app = Mock(cwd=self.root, busy=False)
        self.app.trusted.return_value = True
        self.app.agent.cfg = {'model': 'chosen-model'}
        self.app.select.return_value = None
        self.send = lambda msg: self.ui.Interactive.handle(self.app, msg)

    def test_direct_requests(self):
        self.assertEqual(chat.classify(self.rust), ('rust', 'src/lib.rs', None))
        self.assertEqual(chat.classify('Please edit `App.rs` to log errors'), ('rust', 'App.rs', None))
        self.assertEqual(chat.classify(self.table), ('table', 'sales.csv', 'report.json'))
        self.assertEqual(chat.classify('Sum report.json by store into sums.csv'), ('table', 'report.json', 'sums.csv'))
        self.send('Fix failing Python tests in src')
        self.fix.assert_called_once_with(self.app, 'src Fix failing Python tests in src')

    def test_no_routing(self):
        for line in ['hello', 'what is Rust?', 'how do I fix src/lib.rs?', '/hn', '!echo x.rs',
                     'fix src/../../lib.rs', 'fix ../src/lib.rs', 'fix /src/lib.rs', 'fix x.rs and /b.rs',
                     'fix x.rs and y.rs', 'fix x.rs\nmore', 'fix x.rs [Image #1]', ' fix x.rs',
                     'write report.json from sales.csv grouped by name, sum cost', 'fix x.rs without edits']:
            self.assertIsNone(chat.classify(line), line)
            self.send(line)
            self.native.assert_called_with(self.app, line)
        self.app.select.assert_not_called()

    def test_busy_untrusted_normal_and_cancel(self):
        self.app.busy = True
        self.send(self.rust)
        self.app.busy = False
        self.app.trusted.return_value = False
        self.send(self.rust)
        self.app.select.assert_not_called()
        self.app.trusted.return_value = True
        with patch.object(chat, 'quick') as quick:
            self.app.select.side_effect = [1, None, 2]
            for _ in range(3):
                self.send(self.rust)
            self.assertEqual(self.native.call_count, 3)
            quick.assert_not_called()

    def test_local_help_and_actions(self):
        self.send('What can Hyperhand do?')
        self.app.say.assert_called_once_with(chat.GUIDE)
        self.send('show my usage')
        self.native.assert_called_once_with(self.app, '/usage')
        self.send('switch to deepseek')
        self.native.assert_called_with(self.app, 'switch to deepseek')

    def test_one_call_rust_review(self):
        path = self.root / 'src/lib.rs'
        path.parent.mkdir()
        path.write_text('old')
        for approval, expected in [(0, 'old'), (1, 'new')]:
            self.app.select.side_effect = [0, approval]
            with patch.object(chat, 'plan', return_value='["old","new"]') as plan:
                self.send(self.rust)
                plan.assert_called_once()
                self.assertEqual(path.read_text(), expected)
        self.native.assert_not_called()

    def test_no_retry_no_following_symlinks(self):
        src = self.root / 'src'
        src.mkdir()
        link = src / 'lib.rs'
        link.symlink_to(self.root / 'another.rs')
        self.app.select.return_value = 0
        with patch.object(chat, 'plan', side_effect=ValueError('rejected')) as plan:
            self.send(self.rust)
            plan.assert_not_called()
            link.unlink()
            link.write_text('old')
            self.send(self.rust)
            plan.assert_called_once()
            self.assertEqual(link.read_text(), 'old')
            self.native.assert_not_called()

    def test_table_shares_headers_not_rows(self):
        (self.root/'sales.csv').write_text('store,price\nSECRET_ROW,3\n')
        target = self.root/'report.json'
        answer = json.dumps(dict(key='store', count=None, sums={'total':['price']},
                                 integers=[], round='half-up'))
        self.app.select.side_effect = [0, 0, 0, 1, 0]
        with patch.object(chat, 'plan', return_value=answer) as plan:
            self.send(self.table)
            self.assertFalse(target.exists())
            self.assertNotIn('SECRET_ROW', plan.call_args.args[1])
            self.send(self.table)
            self.assertEqual(json.loads(target.read_text())[0]['total'], '3.00')
            self.send(self.table)
            self.assertEqual(plan.call_count, 2)
