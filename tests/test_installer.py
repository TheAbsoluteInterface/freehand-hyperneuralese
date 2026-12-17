"""Filesystem and failure-path tests; never operate on the calling user's installation."""
import fcntl
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import MagicMock, Mock, patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE))
spec = importlib.util.spec_from_file_location('hyperhand_installer', SOURCE / 'install.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class Installer(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name)
        root = home / 'installation'
        root.mkdir()
        command = home / 'bin/freehand-hyperneuralese'
        command.parent.mkdir()
        values = dict(HOME=home, ROOT=root, COMMAND=command, SHORT=command.with_name('hyperhand'),
                      RC=home / '.bashrc', STAMP=root / '.managed-v1', STATE=root / '.release-state.json')
        for name, value in values.items():
            context = patch.object(installer, name, value)
            context.start()
            self.addCleanup(context.stop)
        command.write_bytes(b'old launcher')
        installer.STAMP.write_bytes(b'old launcher')
        installer.SHORT.symlink_to(command.name)
        self.root = root

    def test_atomic_write_failure_leaves_original_and_no_temporary_file(self):
        path = self.root / 'state'
        path.write_bytes(b'old')
        before = set(self.root.iterdir())
        with patch.object(installer.os, 'replace', side_effect=OSError('disk error')):
            with self.assertRaises(OSError):
                installer.atomic_write(path, b'new')
        self.assertEqual(path.read_bytes(), b'old')
        self.assertEqual(set(self.root.iterdir()), before)

    def test_activation_failure_restores_bootstrap_and_state(self):
        installer.write_state({'schema': 1, 'active': '.', 'previous': None, 'backup': None})
        state = installer.STATE.read_bytes()
        with patch.object(installer, 'write_state', side_effect=OSError('commit failed')):
            with self.assertRaises(OSError):
                installer.activate({'schema': 1, 'active': 'releases/' + 'a' * 24})
        self.assertEqual(installer.COMMAND.read_bytes(), b'old launcher')
        self.assertEqual(installer.STAMP.read_bytes(), b'old launcher')
        self.assertEqual(installer.STATE.read_bytes(), state)
        self.assertFalse((self.root / 'runner.py').exists())
        self.assertTrue(installer.owned_link())

    def test_modified_launcher_is_not_overwritten(self):
        installer.COMMAND.write_bytes(b'custom')
        with self.assertRaisesRegex(SystemExit, 'unmodified'):
            installer.managed()
        self.assertEqual(installer.COMMAND.read_bytes(), b'custom')

    def test_symlinked_bin_is_rejected(self):
        (self.root / 'bin').symlink_to(installer.COMMAND.parent, target_is_directory=True)
        with self.assertRaises(SystemExit):
            installer.managed()

    def test_unknown_state_cannot_escape_root(self):
        for active in ('../other', '/tmp/other', 'releases/../other', None):
            installer.STATE.write_text(json.dumps({'schema': 1, 'active': active}))
            with self.assertRaises(SystemExit):
                installer.read_state()

    def test_shared_runtime_lock_refuses_maintenance(self):
        with (self.root / '.run.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_SH)
            with self.assertRaisesRegex(SystemExit, 'running'):
                with installer.maintenance():
                    self.fail('Maintenance entered with an active runtime lock')

    def test_legacy_process_without_lock_refuses_maintenance(self):
        ready = self.root / 'process-ready'
        process = subprocess.Popen([sys.executable, '-c',
            'import sys,time; from pathlib import Path; Path(sys.argv[2]).touch(); time.sleep(60)',
            str(self.root / 'launch.py'), str(ready)])
        try:
            for _ in range(500):
                if ready.exists():
                    break
                time.sleep(.01)
            self.assertTrue(ready.exists(), 'Legacy process did not become ready')
            self.assertIn(str(process.pid), installer.legacy_processes())
            with self.assertRaisesRegex(SystemExit, 'Close all Hyperhand'):
                with installer.maintenance():
                    self.fail('Legacy process was not detected')
        finally:
            process.terminate()
            process.wait(timeout=5)

    def test_snapshot_keeps_profile_and_symlinks_without_following_them(self):
        profile = self.root / 'profile'
        profile.mkdir()
        (profile / 'session').write_text('old conversation')
        (profile / 'link').symlink_to('/nonexistent/project')
        (self.root / 'selected-icon').write_text('2\n')
        backup = self.root / installer.snapshot()
        (profile / 'session').write_text('new work')
        self.assertEqual((backup / 'profile/session').read_text(), 'old conversation')
        self.assertTrue((backup / 'profile/link').is_symlink())
        self.assertEqual((backup / 'selected-icon').read_text(), '2\n')
        self.assertEqual((profile / 'session').read_text(), 'new work')

    def test_rollback_requires_explicit_data_acknowledgement(self):
        with self.assertRaisesRegex(SystemExit, 'acknowledge-data-risk'):
            installer.rollback()

    def test_package_install_failure_removes_only_candidate(self):
        manifest = installer.target_manifest()
        with patch.object(installer.venv, 'create'), patch.object(installer.subprocess, 'run',
                side_effect=subprocess.CalledProcessError(1, 'pip')):
            with self.assertRaises(subprocess.CalledProcessError):
                installer.prepare_release(manifest)
        self.assertFalse((self.root / 'releases' / installer.release_id(manifest)).exists())
        self.assertEqual(installer.COMMAND.read_bytes(), b'old launcher')

    def test_failed_upgrade_activation_keeps_profile_and_old_state(self):
        profile = self.root / 'profile'
        profile.mkdir()
        (profile / 'session').write_text('keep me')
        candidate = 'releases/' + 'a' * 24
        (self.root / candidate).mkdir(parents=True)
        with patch.object(installer, 'legacy_processes', return_value=[]), \
                patch.object(installer, 'prepare_release', return_value=candidate), \
                patch.object(installer, 'smoke'), \
                patch.object(installer.subprocess, 'check_output', return_value='0.1.3\n'), \
                patch.object(installer, 'activate', side_effect=OSError('activation failed')):
            with self.assertRaises(OSError):
                installer.upgrade()
        self.assertFalse(installer.STATE.exists())
        self.assertFalse((self.root / candidate).exists())
        self.assertEqual((profile / 'session').read_text(), 'keep me')
        self.assertEqual(list((self.root / 'recovery').iterdir()), [])

    def test_prepared_release_returns_release_name_not_last_copied_file(self):
        manifest = installer.target_manifest()
        with patch.object(installer.venv, 'create'), patch.object(installer.subprocess, 'run'), \
                patch.object(installer, 'smoke'):
            name = installer.prepare_release(manifest)
        self.assertEqual(name, 'releases/' + installer.release_id(manifest))
        self.assertEqual(json.loads((self.root / name / 'manifest.json').read_text()), manifest)

    def test_compatibility_failure_discards_candidate_without_touching_active(self):
        manifest = installer.target_manifest()
        with patch.object(installer.venv, 'create'), patch.object(installer.subprocess, 'run'), \
                patch.object(installer, 'smoke', side_effect=SystemExit('unsupported')):
            with self.assertRaisesRegex(SystemExit, 'unsupported'):
                installer.prepare_release(manifest)
        self.assertFalse((self.root / 'releases' / installer.release_id(manifest)).exists())
        self.assertEqual(installer.COMMAND.read_bytes(), b'old launcher')

    def test_malformed_state_is_refused_without_traceback(self):
        for state in ([], None, 'invalid', 17):
            installer.STATE.write_text(json.dumps(state))
            with self.assertRaisesRegex(SystemExit, 'Invalid managed release state'):
                installer.read_state()

    def test_smoke_does_not_inherit_provider_credentials_or_real_profile(self):
        with patch.dict('os.environ', {'OPENAI_API_KEY': 'synthetic-secret', 'FREEHAND_HOME': '/real-profile'}), \
                patch.object(installer.subprocess, 'run') as run:
            installer.smoke(self.root)
        self.assertEqual(run.call_count, 2)
        for call in run.call_args_list:
            env = call.kwargs['env']
            self.assertNotIn('OPENAI_API_KEY', env)
            self.assertNotEqual(env['FREEHAND_HOME'], '/real-profile')
            self.assertNotEqual(env['HOME'], str(installer.HOME))

    def test_runner_refuses_malformed_or_symlinked_state(self):
        installer.STATE.write_text('[]')
        with self.assertRaises(ValueError):
            installer.dispatch.active_release(self.root)
        installer.STATE.unlink()
        target = self.root / 'external-state'
        target.write_text('{"schema": 1, "active": "."}')
        installer.STATE.symlink_to(target)
        with self.assertRaises(ValueError):
            installer.dispatch.active_release(self.root)

    def test_runner_refuses_symlinked_release_storage(self):
        outside = self.root.parent / 'outside'
        outside.mkdir()
        (outside / ('a' * 24)).mkdir()
        (self.root / 'releases').symlink_to(outside, target_is_directory=True)
        installer.write_state({'schema': 1, 'active': 'releases/' + 'a' * 24})
        with self.assertRaises(ValueError):
            installer.dispatch.active_release(self.root)

    def scan_process(self, arguments, environment):
        process = MagicMock()
        process.name = '123456789'
        process.stat.return_value.st_uid = installer.os.getuid()
        command = Mock()
        environ = Mock()
        for target, value in ((command, arguments), (environ, environment)):
            if isinstance(value, Exception):
                target.read_bytes.side_effect = value
            else:
                target.read_bytes.return_value = value
        process.__truediv__.side_effect = {'cmdline': command, 'environ': environ}.__getitem__
        procfs = Mock()
        procfs.iterdir.return_value = [process]
        with patch.object(installer, 'Path', return_value=procfs):
            found = installer.legacy_processes()
        return found, environ

    def test_unrelated_process_with_private_environment_does_not_block(self):
        found, _ = self.scan_process(b'/usr/bin/runner-worker\0', PermissionError('private process'))
        self.assertEqual(found, [])

    def test_identified_legacy_process_blocks_even_with_private_environment(self):
        found, environ = self.scan_process(bytes(str(self.root / 'venv/bin/python'), 'utf-8') + b'\0',
                                           PermissionError('private process'))
        self.assertEqual(found, ['123456789'])
        environ.read_bytes.assert_not_called()

    def test_profile_environment_identifies_process_without_rooted_command(self):
        found, _ = self.scan_process(b'/usr/bin/python3\0-m\0freehand\0',
                                    bytes('FREEHAND_HOME=' + str(self.root / 'profile'), 'utf-8') + b'\0')
        self.assertEqual(found, ['123456789'])

    def test_private_command_still_allows_environment_attribution(self):
        found, _ = self.scan_process(PermissionError('private command'),
                                    bytes('FREEHAND_SESSION=' + str(self.root / 'profile/sessions/example'), 'utf-8') + b'\0')
        self.assertEqual(found, ['123456789'])

    def test_disappearing_process_does_not_block(self):
        found, _ = self.scan_process(FileNotFoundError('exited'), b'')
        self.assertEqual(found, [])

    def test_bootstrap_dependencies_precede_visible_launcher(self):
        paths = list(installer.bootstrap_files())
        self.assertEqual(paths[-1], installer.COMMAND)
        self.assertLess(paths.index(self.root / 'runner.py'), paths.index(self.root / 'bin/hn'))

    def test_late_install_collision_preserves_unrelated_command(self):
        installer.STAMP.unlink()
        with self.assertRaises(FileExistsError):
            installer.activate({'schema': 1, 'active': '.'}, fresh=True)
        self.assertEqual(installer.COMMAND.read_bytes(), b'old launcher')
        self.assertFalse(installer.STAMP.exists())

    def test_interrupted_after_state_commit_keeps_new_bootstrap(self):
        write = installer.write_state
        def interrupt(state):
            write(state)
            raise KeyboardInterrupt
        state = {'schema': 1, 'active': '.', 'previous': None}
        with patch.object(installer, 'write_state', side_effect=interrupt), self.assertRaises(KeyboardInterrupt):
            installer.activate(state)
        self.assertEqual(installer.read_state(), state)
        self.assertTrue((self.root / 'runner.py').is_file())
        self.assertEqual(installer.COMMAND.read_bytes(), installer.STAMP.read_bytes())

    def test_unrelated_snapshot_and_release_survive_pruning(self):
        backup = self.root / 'recovery/before-upgrade-archive'
        other = self.root / 'releases' / ('b' * 24)
        for path in (backup, other):
            path.mkdir(parents=True)
            (path / 'manifest.json').write_text('precious')
        old = {'backup': installer.snapshot()}
        new = {'backup': installer.snapshot()}
        installer.prune(old, new)
        self.assertFalse((self.root / old['backup']).exists())
        self.assertTrue((self.root / new['backup']).exists())
        for path in (backup, other):
            self.assertEqual((path / 'manifest.json').read_text(), 'precious')

    def test_unmarked_directory_not_treated_as_abandoned_install(self):
        manifest = installer.target_manifest()
        path = self.root / 'releases' / installer.release_id(manifest)
        path.mkdir(parents=True)
        (path / 'private').write_text('keep')
        with self.assertRaisesRegex(SystemExit, 'Unrecognized'):
            installer.prepare_release(manifest)
        self.assertEqual((path / 'private').read_text(), 'keep')

    def test_missing_or_unsafe_state_fails_closed(self):
        with self.assertRaisesRegex(ValueError, 'Missing'):
            installer.dispatch.active_release(self.root)
        installer.write_state({'schema': 1, 'active': '.', 'backup': 'recovery/../profile'})
        with self.assertRaises(SystemExit):
            installer.read_state()
        installer.STATE.unlink()
        (self.root / 'selected-icon').symlink_to(installer.COMMAND)
        with self.assertRaisesRegex(SystemExit, 'Icon'):
            installer.snapshot()

    def test_manifest_must_match_its_release_id(self):
        with self.assertRaisesRegex(SystemExit, 'manifest'):
            installer.verify_files(self.root, {'files': {}})

    def test_fast_and_general_state_readers_agree(self):
        name = 'releases/' + 'a' * 24
        for active, previous, backup in [(name, None, None), (name, '.', 'recovery/before-upgrade-check_123'),
                                         ('.', name, 'recovery/before-upgrade-check_123')]:
            state = dict(schema=1, active=active, previous=previous, backup=backup)
            for text in [json.dumps(state, indent=2) + '\n', json.dumps(state), json.dumps(state, sort_keys=True)]:
                self.assertEqual(installer.dispatch.state_target(text), json.loads(text)['active'])
            text = json.dumps(state, indent=2) + '\n'
            for bad in [text[:-2], text.replace('"schema": 1', '"schema": 2'),
                        text.replace('"active": "', '"active": "../')]:
                with self.assertRaises(ValueError):
                    installer.dispatch.state_target(bad)
