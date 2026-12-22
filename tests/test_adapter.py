import sys
import subprocess
import tempfile
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'adapter'))
import launch
import night_grips


class Adapter(unittest.TestCase):
    task = 'Write totals for sales.csv grouped by region to out.csv. Verify two decimals half-even.'

    def test_rejected_stream_stops_without_retry_or_transport_fallback(self):
        from freehand.runtime import agent
        with patch.object(agent, 'NON_RETRYABLE_CODES', agent.NON_RETRYABLE_CODES.copy()), \
                patch.object(agent.Agent, 'failure_text', agent.Agent.failure_text):
            agent.NON_RETRYABLE_CODES.discard('invalid_prompt')
            launch.handle_invalid_prompt()
            launch.handle_invalid_prompt()
            client = Mock(meta={}, edited_pending=False, _last_transport='websocket', _ws_off=False)
            client._retry_limit.return_value = 6
            client.credentials.return_value = ('test', 'api_key')
            body = '{"type":"error","error":{"code":"invalid_prompt","message":"Prompt rejected."}}'
            client._send_request.side_effect = agent.StreamFailure('invalid_prompt', body)
            with self.assertRaises(agent.ModelError) as err:
                agent.Agent.call_model(client)
            client._send_request.assert_called_once()
            client._backoff.assert_not_called()
            client.fallback_http.assert_not_called()
            text = agent.Agent.failure_text(client, err.exception)
            self.assertIn('invalid_prompt', text)
            self.assertIn('Prompt rejected.', text)
            self.assertNotIn('could not be read', text)
            client._send_request.side_effect = [agent.StreamInterrupted('interrupted'), {'ok': True}]
            self.assertEqual(agent.Agent.call_model(client), {'ok': True})
            client._backoff.assert_called_once()

    def test_compact_templates_for_new_sessions_only(self):
        from freehand import session
        for table in (False, True):
            target = SimpleNamespace(PROMPT=session.PROMPT)
            launch.select_prompt(target, table=table)
            self.assertNotEqual(target.PROMPT, session.PROMPT)
            text = target.PROMPT.read_text(encoding='utf-8')
            self.assertLess(len(text), len(session.PROMPT.read_text(encoding='utf-8')))
            if table:
                self.assertIn('JSON', text)
                self.assertNotIn('{transcript_path}', text)
            else:
                self.assertIn('{transcript_path}', text)
                self.assertIn('{image_part}', text)

    def test_never_change_a_custom_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            custom = Path(tmp) / 'prompt.md'
            custom.write_text('Keep my instructions.', encoding='utf-8')
            for table in (False, True):
                target = SimpleNamespace(PROMPT=custom)
                launch.select_prompt(target, table=table)
                self.assertEqual(target.PROMPT, custom)
            self.assertEqual(custom.read_text(), 'Keep my instructions.')

    def test_route_once(self):
        result = launch.optimize(self.task)
        self.assertIn('--round 2 half-even --verify', result)
        self.assertEqual(launch.optimize(result), result)

    def test_no_implicit_rules(self):
        for text in ('hello', '/' + self.task, self.task + ' or half-up', self.task[:-10],
                     self.task.replace('Verify', 'Show'), 'x' * 4000 + self.task):
            self.assertEqual(launch.optimize(text), text)

    def test_local_review(self):
        with patch.object(launch, 'brief', return_value='brief') as collect:
            for trust, answers, runs, sends in [(False, [], 0, 0), (True, [0], 0, 0),
                                                 (True, [1, 0], 1, 0), (True, [1, 1], 1, 1)]:
                collect.reset_mock()
                app = Mock(cwd=Path.cwd())
                app.trusted.return_value = trust
                app.select.side_effect = answers
                app.wait.side_effect = lambda label, callback: (True, callback())
                launch.fix(app, 'src')
                self.assertEqual(collect.call_count, runs)
                self.assertEqual(app.start_turn.call_count, sends)

    def test_frames(self):
        for light in (True, False):
            frames = set()
            for phase in range(60):
                rows = night_grips.banner_frame(phase, light)
                self.assertEqual([len(row) for row in rows], [37] * 18)
                frames.add(tuple(row.plain for row in rows))
            self.assertEqual(len(frames), 60)

    def test_startup(self):
        from freehand import ui
        import hn_globe
        import icon_studies
        with patch.object(icon_studies, 'CHOICE') as choice, patch.object(ui.Interactive, 'print_banner'), \
                patch('axis_spin.animate') as animate, patch.object(ui, 'plan_text', return_value='Using test'):
            choice.read_text.return_value = 'night:1'
            hn_globe.install(ui)
            app = SimpleNamespace(agent=SimpleNamespace(cfg={'model': 'mock'}), cwd=Path.cwd(),
                                  renderer=SimpleNamespace(p=ui.style.PALETTES['dark']))
            console = Mock(width=100, height=32)
            ui.Interactive.print_banner(app, console)
            animate.assert_called_once()
            block = console.print.call_args.args[0]
            frame = block.build()
            self.assertEqual(len(frame.renderables), 18)
            self.assertIn(night_grips.banner_frame(12, False)[8].plain, frame.renderables[8].plain)

    def test_native_say_sanitizes_local_review_output(self):
        from freehand import ui
        app = SimpleNamespace(renderer=Mock())
        ui.Interactive.say(app, 'review \x1b]52;c;clipboard\x07 safe \x1b[2J')
        shown = app.renderer.info.call_args.args[0].plain
        self.assertNotIn('\x1b', shown)
        self.assertNotIn('\x07', shown)

    def test_custom_banner_sanitizes_model_plan_and_path(self):
        from freehand import ui
        import hn_globe
        import icon_studies
        with patch.object(icon_studies, 'CHOICE') as choice, patch.object(ui.Interactive, 'print_banner'), \
                patch('axis_spin.animate'), patch.object(ui, 'plan_text', return_value='Using \x1b[2J plan'), \
                patch.object(ui, 'short_path', return_value='project \x1b]52;c;evil\x07'):
            choice.read_text.return_value = 'night:1'
            hn_globe.install(ui)
            app = SimpleNamespace(agent=SimpleNamespace(cfg={'model': 'model \x1b[2J'}), cwd=Path.cwd(),
                                  renderer=SimpleNamespace(p=ui.style.PALETTES['dark']))
            console = Mock(width=160, height=32)
            ui.Interactive.print_banner(app, console)
            frame = console.print.call_args.args[0].build()
            for row in frame.renderables:
                self.assertNotIn('\x1b', row.plain)
                self.assertNotIn('\x07', row.plain)

    def test_configured_adapter_preserves_native_dispatch_and_shared_auth(self):
        # Patches are process-local; do not leak configured UI methods into other tests.
        code = r"""
import os,sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
sys.path.insert(0, sys.argv[1])
import launch
from freehand import cli,ui
from freehand.runtime import auth
home=Path(sys.argv[2]); standard=home/'signin'
os.environ['FREEHAND_HOME']=str(standard)
launch.PROFILE=home/'profile'
native_command=Mock(return_value='native')
native_compose=Mock(return_value=('plain text',[],[],[]))
native_print=Mock(return_value=17)
ui.Interactive.command=native_command
ui.Interactive.compose=native_compose
cli.run_print=native_print
launch.configure()
assert auth.Store().root==standard
assert auth.Store(home/'explicit').root==home/'explicit'
assert os.environ['FREEHAND_HOME']==str(launch.PROFILE)
assert '/hnfix' in ui.COMMANDS and '/hnfix' in ui.NEEDS_ARG
app=Mock()
assert ui.Interactive.command(app,'/status')=='native'
native_command.assert_called_once_with(app,'/status')
ui.Interactive.command(app,'/hn')
assert '/hnfix' in app.say.call_args.args[0]
assert ui.Interactive.compose(app,'input')==('plain text',[],[],[])
assert cli.run_print('ordinary task')==17
native_print.assert_called_once_with('ordinary task')
assert cli.run_print('/hnfix src')==2
assert cli.cmd_update(None)==2
assert not (standard/'auth.json').exists()
"""
        with tempfile.TemporaryDirectory() as home:
            subprocess.run([sys.executable, '-IB', '-c', code,
                            str(Path(__file__).resolve().parents[1] / 'adapter'), home], check=True,
                           capture_output=True, text=True)

    def test_unknown_freehand_version_is_rejected_before_patching(self):
        import freehand
        from freehand.runtime import auth
        store = auth.Store
        with patch.object(freehand, '__version__', '99.0'), patch.dict('os.environ'):
            with self.assertRaisesRegex(SystemExit, 'Unsupported Freehand'):
                launch.configure()
        self.assertIs(auth.Store, store)

    def test_usage_note_preserves_counters_and_does_not_intercept_other_notes(self):
        from freehand.runtime.agent import Agent
        example = SimpleNamespace(cfg={'context_window': 272000}, meta=dict(
            turn=19, last_context_tokens=12123, input_tokens=110101, cached_tokens=50800,
            output_tokens=2829, cost_usd=1.23, t0=0))
        with patch('freehand.runtime.agent.now', return_value=90):
            note = Agent.status_line(example)
        self.assertEqual(launch.compact_usage(note),
                         'T19 ctx12123/272000 total in110101 cached50800 out2829 $1.23 1.5min')
        for unknown in ('', 'warning', 'note\n' + note, note + '\nCheck quota', note + '!',
                        note.replace('12,123', '12,12'), note.replace('cached', 'cache')):
            self.assertEqual(launch.compact_usage(unknown), unknown)
        self.assertNotIn('$', launch.compact_usage(note.replace(' | $1.23', '')))
        self.assertIn('ctx12123 total', launch.compact_usage(note.replace(' / 272,000', '')))

    def test_real_agent_note_delivery_and_logs(self):
        from freehand.runtime.agent import Agent
        from freehand.runtime import auth
        from freehand import cli, ui
        agent = SimpleNamespace(provider=Mock())
        note = ('[harness] turn 2 | context 4,000 tokens | total in 5,000 '
                '(cached 1,280) out 650 | 0.2 min elapsed')
        with patch.dict('os.environ'), patch.object(Agent, 'append_note', Agent.append_note), \
                patch.object(auth, 'Store', auth.Store), patch.object(ui, 'COMMAND_GROUPS', []), \
                patch.object(ui, 'COMMANDS', {}), patch.object(ui, 'NEEDS_ARG', set()), \
                patch.multiple(ui.Interactive, command=Mock(), compose=Mock(), handle=Mock(), print_banner=Mock()), \
                patch.multiple(cli, run_print=Mock(), run_interactive=Mock(), cmd_login=Mock(),
                               cmd_logout=Mock(), cmd_update=Mock()):
            status = Agent.status_line
            launch.configure()
            Agent.append_note(agent, note)
            agent.provider.add_note.assert_called_once_with(agent, launch.compact_usage(note))
            Agent.append_note(agent, note + '\nwarning')
            agent.provider.add_note.assert_called_with(agent, note + '\nwarning')
            self.assertIs(Agent.status_line, status)

    def test_fast_paths_still_reject_unsupported_versions(self):
        with patch('freehand.__version__', '99.0'):
            with self.assertRaisesRegex(SystemExit, 'Unsupported Freehand'):
                launch.check_version()

    def test_verified_hint_uses_requested_aggregates(self):
        count = launch.optimize(self.task + ' Include an integer count.')
        self.assertIn('--count N', count)
        self.assertNotIn('--integer U', count)
        units = launch.optimize(self.task + ' Include signed integer units.')
        self.assertNotIn('--count', units)
        self.assertIn("--sum U=A --integer U --sum 'S=A*B'", units)
        self.assertTrue(units.endswith('--round 2 half-even --verify'))

    def test_timed_out_brief_stays_local(self):
        app = Mock()
        app.trusted.return_value = True
        app.select.return_value = 1
        app.wait.side_effect = subprocess.TimeoutExpired('hn', 145)
        launch.fix(app, 'src')
        app.start_turn.assert_not_called()
        self.assertIn('No message sent', app.say.call_args.args[0])
