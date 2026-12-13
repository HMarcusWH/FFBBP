"""Boundary controls for current-source and historical-owner verification."""
from __future__ import annotations

from contextlib import contextmanager
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev57_source as current
import dev57_replay as replay
import dev56_profiles


class SourceBoundaries(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / 'repo'
        self.source = self.root / 'runtime/source'
        self.evidence = self.root / 'verification/evidence'
        self.source.mkdir(parents=True)
        self.evidence.mkdir(parents=True)
        paths = ('ffbbp/common.py', *sorted(current.CHANGED_TESTS))
        for name in paths:
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('original\n')
        self.old = current.sweep.inventory(self.source)
        raw = current.sweep.canonical(self.old)
        (self.evidence / 'DEV56_SOURCE.json').write_bytes(raw)
        for name in current.CHANGED_TESTS:
            (self.source / name).write_text('reviewed change\n')
        self.files = current.sweep.inventory(self.source)
        self.manifest = self.evidence / 'DEV57_SOURCE.json'
        self.manifest.write_bytes(current.sweep.canonical(self.files))
        patcher = mock.patch.multiple(current, ROOT=self.root, SOURCE=self.source,
                                      EVIDENCE=self.evidence, CURRENT=self.manifest,
                                      BASE_SOURCE_SHA256=current.sweep.sha(raw))
        patcher.start()
        self.addCleanup(patcher.stop)

    def write_current_manifest(self):
        self.manifest.write_bytes(current.sweep.canonical(current.sweep.inventory(self.source)))

    def test_allowed_test_only_changes_are_bound_to_actual_bytes(self):
        result = current.check_current()
        self.assertTrue(result['production_source_unchanged'])
        self.assertFalse(result['release_authorized'])
        self.assertEqual(result['source_sha256'], current.file_digest(self.manifest))

    def test_archived_owner_cannot_be_substituted_for_current(self):
        for name in current.CHANGED_TESTS:
            (self.source / name).write_text('original\n')
        self.write_current_manifest()
        with self.assertRaisesRegex(ValueError, 'unexpected DEV57 source changes'):
            current.check_current()

    def test_production_change_cannot_be_admitted_by_replacing_current_map(self):
        (self.source / 'ffbbp/common.py').write_text('different production source\n')
        self.write_current_manifest()
        with self.assertRaisesRegex(ValueError, 'unexpected DEV57 source changes'):
            current.check_current()

    def test_replaced_current_map_must_match_source(self):
        altered = dict(self.files)
        altered[next(iter(current.CHANGED_TESTS))] = '0' * 64
        self.manifest.write_bytes(current.sweep.canonical(altered))
        with self.assertRaisesRegex(ValueError, 'inventory mismatch'):
            current.check_current()

    def test_original_map_pin_cannot_be_silently_reissued(self):
        (self.evidence / 'DEV56_SOURCE.json').write_bytes(current.sweep.canonical(self.files))
        with self.assertRaisesRegex(ValueError, 'DEV56 source map changed'):
            current.check_current()

    def test_hidden_untracked_source_input_is_rejected(self):
        (self.source / '.unexpected-input.json').write_text('{}\n')
        with self.assertRaisesRegex(ValueError, 'source path set changed'):
            current.check_current()

    def test_linked_source_input_is_rejected(self):
        path = self.source / 'ffbbp/common.py'
        path.unlink()
        external = self.base / 'original.py'
        external.write_text('original\n')
        path.symlink_to(external)
        with self.assertRaisesRegex(ValueError, 'linked source input'):
            current.check_current()

    def test_historical_commands_run_only_in_archived_checkout(self):
        historical = self.base / 'historical'

        @contextmanager
        def checkout():
            yield historical

        with mock.patch.object(current, 'historical_checkout', checkout), \
             mock.patch.object(current.subprocess, 'run') as command:
            result = current.historical_controls()
        self.assertFalse(result['current_candidate_tests'])
        self.assertFalse(result['release_authorized'])
        self.assertEqual(result['validated_commit'], current.BASE_COMMIT)
        self.assertEqual(command.call_count, 3)
        for call in command.call_args_list:
            argv = call.args[0]
            self.assertTrue(Path(argv[3]).is_relative_to(historical))
            self.assertEqual(call.kwargs['cwd'], historical)

    def test_replay_rejects_reuse_or_in_repo_destination_before_staging(self):
        existing = self.base / 'retained'
        existing.mkdir()
        marker = existing / 'keep.txt'
        marker.write_text('retained\n')
        proposed = self.root / 'new-private-output'
        with mock.patch.object(replay, 'ledger', return_value={}), \
             mock.patch.object(replay, 'stage') as stage:
            for path in (existing, proposed):
                args = type('Arguments', (), {'out': path})()
                with self.subTest(path=path.name), self.assertRaisesRegex(ValueError, 'new external output'):
                    replay.run(args)
            stage.assert_not_called()
        self.assertEqual(marker.read_text(), 'retained\n')
        self.assertFalse(proposed.exists())

    def test_u06_child_boundary_does_not_inherit_home_or_profile(self):
        captured = {}
        outcomes = {str(n): {'outcome': 'passed'} for n in range(23)}

        def measure(*args, **kwargs):
            captured.update(current.sweep.child_environment(self.source, self.base, self.base / 'collection.json'))
            return {'receipt_valid': True, 'all_passed': True, 'outcomes': outcomes}

        with mock.patch.dict(current.os.environ, {
                'HOME': '/synthetic-private-home', 'USERPROFILE': '/synthetic-profile',
                'FFBBP_N24_INPUT_DIR': '/synthetic-fixtures'}, clear=True), \
             mock.patch.object(dev56_profiles, 'native_probe', return_value=({}, {})), \
             mock.patch.object(current.sweep, 'run_module', side_effect=measure), \
             mock.patch.object(sys, 'path', list(sys.path)):
            current.u06(self.base / 'u06-results')
        self.assertNotIn('HOME', captured)
        self.assertNotIn('USERPROFILE', captured)
        self.assertNotIn('FFBBP_N24_INPUT_DIR', captured)


if __name__ == '__main__':
    unittest.main()
