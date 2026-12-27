"""Mutation checks for the two-run comparison."""
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest

compare = runpy.run_path(str(Path(__file__).with_name('compare.py')))


class Comparison(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.a, self.b = (Path(temp.name) / side for side in ('a', 'b'))
        for index, work in enumerate((self.a, self.b)):
            for name in compare['TIMED']:
                path = work / 'final' / name
                path.parent.mkdir(parents=True)
                path.write_text(json.dumps(dict(elapsed_seconds=index, seed=17)))
            for n in range(117):
                (work / f'final/{n}.json').write_text('{"score": 1}')

    def test_timing_only(self):
        report = compare['compare_files'](self.a, self.b)
        self.assertEqual(report['byte_identical'], 117)
        self.assertEqual(set(report['only_elapsed_seconds_differ']), compare['TIMED'])

    def test_changed_seed(self):
        (self.b / 'final/demo/run.json').write_text('{"elapsed_seconds": 1, "seed": 18}')
        with self.assertRaisesRegex(ValueError, 'demo/run.json'):
            compare['compare_files'](self.a, self.b)

    def test_changed_result(self):
        (self.b / 'final/0.json').write_text('{"score": 2}')
        with self.assertRaisesRegex(ValueError, '0.json'):
            compare['compare_files'](self.a, self.b)

    def test_both_missing_same_output(self):
        for work in (self.a, self.b):
            (work / 'final/0.json').unlink()
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            compare['compare_files'](self.a, self.b)

    def test_same_run_twice(self):
        with self.assertRaisesRegex(ValueError, 'different run folders'):
            compare['receipts'](self.a, self.a)


if __name__ == '__main__':
    unittest.main()
