"""Offline suite: real Freehand adapter, fake usage windows, zero API traffic."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'adapter'))
from types import SimpleNamespace

import launch
import menial as m
import menial_budget as b
import menial_worker as worker
import pen_local as pen
from freehand import ui
from freehand.runtime import providers
from freehand.runtime.agent import Agent, ModelError


class Check(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        root = Path(cls.temp.name)
        os.environ['HOME'] = str(root)
        os.environ.pop('FREEHAND_HOME', None)
        m.ROOT = root / 'menial'
        m.SETTINGS = m.ROOT / 'settings.json'
        pen.ENABLED = root / 'pen'
        launch.configure()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        m.SETTINGS.unlink(missing_ok=True)
        pen.ENABLED.unlink(missing_ok=True)
        self.a = Agent(m.ROOT / 'example')
        self.a.cfg['auth'] = 'chatgpt'
        self.a.provider = providers.get(self.a.cfg['provider'])
        self.app = SimpleNamespace(say=lambda text: text)
        self.s = m.DEFAULT | {
            'base': 36,
            'reset': 900,
            'last': 36,
            'budget': 10,
            'paired': True,
            'remote': 0,
            'local': 0,
            'tokens': 0,
            'owner': os.getpid(),
            'family': 'openai',
            'plan': True,
        }

    def cmd(self, t):
        return ui.Interactive.command(self.app, '/menial ' + t)

    def test_command(self):
        self.assertIn('/menial', ui.COMMANDS)
        self.assertFalse(m.settings()['enabled'])
        self.assertIn('Menial on', self.cmd('true'))
        self.cmd('model gpt-5.6-luna')
        self.cmd('split 65')
        self.assertEqual(m.settings()['openai'], 'gpt-5.6-luna')
        self.assertEqual(m.settings()['split'], 65)
        self.assertIn('Menial off', self.cmd('false'))
        self.assertFalse(m.settings()['enabled'])

    def test_reject(self):
        for arg in (
            'yes',
            'model $(x)',
            'model --bad',
            'split -1',
            'split 101',
            'slots 0',
            'effort other',
        ):
            self.assertEqual(self.cmd(arg), m.USAGE)
        self.assertEqual(m.settings(), m.DEFAULT)

    def test_message(self):
        self.assertEqual(b.allocation('Use only 10% of the codex usage on this task'), 10)
        self.assertEqual(b.allocation('Spend no more than 7.5% usage on this.'), 7.5)
        self.assertEqual(b.allocation('Use at most 2% of my Codex quota'), 2)
        self.assertIsNone(
            b.allocation('<context>\nUse 8% Codex usage\n</context>\n\nMake the button 10% bigger')
        )
        self.assertIsNone(b.allocation('reduce token usage by 20%'))
        self.assertRaises(b.Stop, b.allocation, 'Use 0% Codex usage')

    def test_five_ten(self):
        with patch.object(b, 'meter', side_effect=[(n, 900) for n in (36, 40, 41, 45, 46)]):
            self.assertEqual([b.phase(self.s, True) for _ in range(4)], ['cloud', 'cloud', 'pen', 'pen'])
            self.assertRaises(b.Stop, b.phase, self.s, True)

    def test_no_fallback(self):
        with patch.object(b, 'meter', return_value=(41, 900)):
            self.assertEqual(b.phase(self.s, False), 'off')
            self.assertEqual(b.phase(self.s | {'paired': False}, False), 'cloud')

    def test_meter_regression(self):
        for value in [(40, 901), (35, 900)]:
            with patch.object(b, 'meter', return_value=value):
                self.assertRaises(b.Stop, b.phase, self.s, True)
        with patch.object(b, 'meter', return_value=(92, 900)):
            self.assertRaises(
                b.Stop, m.begin, self.a, 'Use only 10% of the Codex usage on this task', m.DEFAULT.copy()
            )

    def test_explicit_budget_overrides_unbudgeted_slots(self):
        with patch.object(b, 'meter', return_value=(39, 900)):
            self.assertEqual(b.phase(self.s | {'remote': 4}, True), 'cloud')

    def test_slots(self):
        self.s.update(budget=None)
        self.assertEqual(
            [b.phase(self.s | {'remote': n}, True) for n in range(4)], ['cloud', 'cloud', 'pen', 'pen']
        )
        self.assertEqual(b.phase(self.s | {'split': 0}, True), 'pen')
        self.assertEqual(b.phase(self.s | {'split': 100, 'remote': 4}, True), 'off')

    def test_disabled(self):
        self.assertIn('Act as the artist', str(self.a.tools))
        self.assertNotIn('hh-', str(self.a.tools))
        pen.ENABLED.touch()
        self.assertIn('hh-pen', str(self.a.tools))
        self.assertNotIn('hh-menial', str(self.a.tools))
        self.assertRaises(b.Stop, worker.dispatch, m.state_path(self.a.h), 'task', 'data')

    def test_identity_and_stop(self):
        pen.ENABLED.touch()
        self.cmd('true')
        a = self.a
        a._menial_path = m.state_path(a.h)
        m.write(a._menial_path, self.s)
        self.assertIn('hh-menial', str(a.tools))
        self.assertNotIn('hh-pen', str(a.tools))
        with patch.object(b, 'meter', return_value=(46, 900)), patch.object(a.provider, 'send') as send:
            self.assertRaises(ModelError, a._send_once, None, 'chatgpt')
            send.assert_not_called()
        m.finish(a._menial_path)

    def test_routing(self):
        pen.ENABLED.touch()
        self.cmd('true')
        path = m.state_path(self.a.h)
        m.write(path, self.s)
        with (
            patch.object(b, 'meter', side_effect=[(40, 900), (41, 900), (46, 900)]),
            patch.object(worker, 'cloud', return_value=('Luna', 70)) as remote,
            patch.object(pen, 'run', return_value='Qwen') as local,
        ):
            self.assertEqual(worker.dispatch(path, 'task', 'x'), 'Luna')
            self.assertEqual(worker.dispatch(path, 'task', 'x'), 'Qwen')
            self.assertRaises(b.Stop, worker.dispatch, path, 'task', 'x')
            self.assertEqual((remote.call_count, local.call_count), (1, 1))
        m.finish(path)
        self.assertFalse(path.exists())

    def test_unknown_provider(self):
        self.a.cfg['api_base'] = 'https://example.com/v1'
        self.assertIsNone(m.begin(self.a, 'hello', m.DEFAULT.copy()))
        self.assertRaises(b.Stop, m.begin, self.a, 'Use only 10% of Codex usage', m.DEFAULT.copy())

    def test_artist_role_survives_resumed_chats(self):
        from freehand.runtime import auth

        self.cmd('true')
        a = Agent(self.a.h)
        a.cfg['auth'] = 'chatgpt'
        self.assertIn('Act as the artist', str(a.tools))
        self.assertEqual(os.environ['HH_SIGNIN_HOME'], str(auth.Store().root))
        a._menial_path = m.begin(a, 'triage', m.settings())
        try:
            self.assertEqual(str(a.tools).count('Act as the artist'), 1)
            self.assertIn('hh-menial', str(a.tools))
            a._menial_route = 'off'
            self.assertNotIn('hh-menial', str(a.tools))
        finally:
            m.finish(a._menial_path)

    def test_wrong_store_rejected(self):
        self.assertRaises(b.Stop, worker.cloud, self.s | {'signin': 'mismatch'}, 'task', 'text')

    def test_setup_rejects_bad_download(self):
        import pen_setup

        target = m.ROOT / 'model.gguf'
        target.parent.mkdir(exist_ok=True)

        def stub(*args, **kwargs):
            target.with_suffix('.part').write_bytes(b'not the model')

        with patch('subprocess.run', side_effect=stub):
            self.assertRaises(ValueError, pen_setup.download, 'unused', target, '000')
        self.assertFalse(target.exists())
        self.assertFalse(target.with_suffix('.part').exists())

    def test_submit(self):
        a = self.a
        self.cmd('true')
        pen.ENABLED.touch()
        a.start()
        a.cfg['auth'] = 'chatgpt'
        a._interactive = True
        with (
            patch('freehand.runtime.agent.plan_signs', return_value=True),
            patch.object(a, 'credentials', return_value=(None, 'chatgpt')),
            patch.object(b, 'meter', side_effect=[(36, 900), (46, 900)]),
            patch.object(a.provider, 'send') as send,
        ):
            status, msg = a.submit('Use only 10% of the Codex usage on this task')
            self.assertEqual(status, 'error')
            self.assertIn('allowance', msg)
            send.assert_not_called()
            self.assertFalse(m.state_path(a.h).exists())


if __name__ == '__main__':
    unittest.main()
