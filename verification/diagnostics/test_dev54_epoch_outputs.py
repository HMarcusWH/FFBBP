"""Exercise complete epoch publication and refusal without changing solver assertions."""
from contextlib import chdir, redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[2] / 'runtime/source'
sys.path.insert(0, str(SOURCE))
from ffbbp import cli, common
from ffbbp.multisensor_group import ExactGroupFieldFilter


DEMO = ('epoch-demo', '--entities', '1', '--epochs', '1')
FILES = {'model.json', 'epochs.json', 'posterior.json', 'run.json'}


def files(path):
    return {p.name: p.read_bytes() for p in path.iterdir()}


class EpochPublication(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def invoke(self, args, out, refused=False):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = cli.main([*map(str, args), '--out', str(out)])
        self.assertEqual(code, 2 if refused else 0, stderr.getvalue())
        if refused:
            self.assertEqual(stdout.getvalue(), '')
            self.assertEqual(json.loads(stderr.getvalue())['status'], 'REFUSED')
        else:
            self.assertEqual(stderr.getvalue(), '')
            self.assertEqual(json.loads(stdout.getvalue())['claim'], 'SOFT_ONLY')

    def test_roundtrip_inputs_results_and_commit_digests(self):
        source, target = self.root / 'demo', self.root / 'replay'
        self.invoke(DEMO, source)
        target.mkdir()
        self.invoke(('epoch-infer', '--model', source / 'model.json',
                     '--epochs-json', source / 'epochs.json'), target)
        self.assertEqual(set(files(source)), FILES)
        self.assertEqual(files(source), files(target))
        record = json.loads((target / 'run.json').read_bytes())
        self.assertEqual(record['schema'], 'FFBBP_EPOCH_RUN_V1')
        for field in ('model', 'epochs', 'posterior'):
            value = json.loads((target / (field + '.json')).read_bytes())
            self.assertEqual(record[field + '_digest'], common.digest(value))

    def test_nonempty_destination_refused_before_input_or_solver_access(self):
        target = self.root / 'run'
        target.mkdir()
        (target / 'keep').write_bytes(b'prior result')
        before = files(target)
        with patch.object(cli, 'load_model') as load, patch.object(ExactGroupFieldFilter, 'run') as run:
            self.invoke(DEMO, target, refused=True)
            self.invoke(('epoch-infer', '--model', 'unused', '--epochs-json', 'unused'),
                        target, refused=True)
            load.assert_not_called()
            run.assert_not_called()
        self.assertEqual(files(target), before)

    def test_inference_failure_does_not_publish_inputs(self):
        for existing in (False, True):
            target = self.root / str(existing)
            if existing:
                target.mkdir()
            with patch.object(ExactGroupFieldFilter, 'run', side_effect=common.NumericInconclusive('unfinished')):
                self.invoke(DEMO, target, refused=True)
            self.assertEqual(target.exists(), existing)
            if existing:
                self.assertEqual(files(target), {})

    def test_interrupted_commit_write_preserves_empty_directory(self):
        target = self.root / 'run'
        target.mkdir()
        write = common.write_json

        def interrupted(path, value):
            if path.name == 'run.json':
                self.assertEqual(files(target), {})
                raise OSError('interrupted')
            write(path, value)

        with patch.object(common, 'write_json', interrupted):
            self.invoke(DEMO, target, refused=True)
        self.assertEqual(files(target), {})
        self.assertEqual(list(self.root.iterdir()), [target])

    def test_working_directory_identity_and_reuse(self):
        target = self.root / 'cwd'
        target.mkdir()
        original = target.stat()
        with chdir(target):
            self.invoke(DEMO, '.')
            self.assertTrue(os.path.samestat(original, Path('.').stat()))
            before = files(Path('.'))
            self.invoke(DEMO, '.', refused=True)
            self.assertEqual(files(Path('.')), before)
        self.assertEqual(set(before), FILES)

    def test_concurrent_publication_preserves_other_run(self):
        target = self.root / 'run'
        write = common.write_json

        def competing(path, value):
            write(path, value)
            if path.name == 'run.json':
                target.mkdir()
                (target / 'other').write_bytes(b'claimed')

        with patch.object(common, 'write_json', competing):
            self.invoke(DEMO, target, refused=True)
        self.assertEqual(files(target), {'other': b'claimed'})
        self.assertEqual(list(self.root.iterdir()), [target])


if __name__ == '__main__':
    unittest.main()
