"""Regression tests for the public reductions, including altered observations."""

import copy
import csv
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


SCRIPT = Path(__file__).with_name('reproduce.py').resolve()
spec = importlib.util.spec_from_file_location('reproduce', SCRIPT)
paper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paper)


class PublicExhibits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = json.loads(SCRIPT.with_name('checksums.json').read_bytes())
        cls.data = paper.sources(cls.reference)
        cls.trials = cls.data['DEV59_BENCHMARK']['sections']['dynamic']['trials']
        cls.outputs = paper.reproduce()

    def rows(self, stem):
        return list(csv.DictReader(io.StringIO(self.outputs[stem + '.csv'].decode())))

    def test_digest_change(self):
        changed = copy.deepcopy(self.reference)
        changed['inputs'][paper.PROGRAMME] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Input changed'):
            paper.sources(changed)

    def test_signed_rounding(self):
        for value, lower, upper in [('1/3', '0.333333', '0.333334'),
                                    ('-1/3', '-0.333334', '-0.333333'),
                                    ('-1/2', '-0.500000', '-0.500000'),
                                    ('-1/10000000', '-0.000001', '0.000000')]:
            self.assertEqual(paper.endpoint(value, upper=False), lower)
            self.assertEqual(paper.endpoint(value, upper=True), upper)
        self.assertEqual(paper.nearest('5/2', 1), '2.5')
        self.assertEqual(paper.nearest('1/4', 1), '0.2')
        self.assertEqual(paper.nearest('3/4', 1), '0.8')

    def test_reference_outside_enclosure(self):
        altered = copy.deepcopy(self.data['DEV59_NUMERICAL'])
        altered['polynomial_cases'][0]['report']['results'][0]['posterior'] = ['0', '1/8']
        with self.assertRaisesRegex(ValueError, 'outside'):
            dict(paper.numerical(altered))

    def test_width_has_fewer_points_than_precision(self):
        self.assertEqual(len(self.rows('f01_polynomial_width')), 346)
        self.assertEqual(len(self.rows('f01_polynomial_precision')), 352)
        self.assertEqual(sum(row['Status'] == 'Exhausted' for row in self.rows('t03_polynomial')), 5)

    def test_unscored_deadlines(self):
        rows = self.rows('f03_resource_tradeoffs')
        self.assertEqual(len(rows), 180)
        failures = [r for r in rows if r['status'] != 'OK']
        self.assertEqual([r['trial'] for r in failures], ['42', '45'])
        for row in failures:
            self.assertEqual((row['solver_seconds'], row['cardinality_error']), ('', ''))
        altered = copy.deepcopy(self.trials)
        altered[42]['errors'] = {'cardinality': 0}
        with self.assertRaisesRegex(ValueError, 'timeout'):
            dict(paper.resource(altered))

    def test_cache_pair_mismatch(self):
        changed = copy.deepcopy(self.data['DEV62_REPETITION'])
        changed['trials'][0]['cached']['posterior_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'posterior_sha256 mismatch'):
            dict(paper.repetitions(dict(self.data, DEV62_REPETITION=changed), self.trials))

    def test_exclude_double_count(self):
        census = copy.deepcopy(self.data['DEV61_CENSUS'])
        census['groups'].append(census['groups'][0])
        with self.assertRaisesRegex(ValueError, 'coverage'):
            dict(paper.census(census))

    def test_five_offline_figures(self):
        with tempfile.TemporaryDirectory() as temporary:
            dest = Path(temporary) / 'figures'
            cmd = [sys.executable, '-I', '-B', str(SCRIPT.with_name('plot.py')), '--out', str(dest)]
            subprocess.run(cmd, check=True, cwd=temporary, capture_output=True)
            plots = {f.stem: ET.parse(f).getroot() for f in dest.glob('*.svg')}
            self.assertEqual(set(plots), {Path(f).stem for f in self.outputs if f.startswith('f')})
            for figure in plots.values():
                self.assertTrue(figure.find('{*}title').text)
            dynamics = plots['f03_resource_tradeoffs']
            dots = dynamics.findall('.//{*}circle') + dynamics.findall('.//{*}rect')
            # Exclude two legend markers and the page background.
            self.assertEqual(len(dots) - 3, 178)
            self.assertIn('G 4/6', ''.join(dynamics.itertext()))

    def test_write_once_outside_the_checkout(self):
        with tempfile.TemporaryDirectory() as temporary:
            dest = Path(temporary) / 'calculated exhibits'
            cmd = [sys.executable, '-I', '-B', str(SCRIPT), '--out', str(dest)]
            subprocess.run(cmd, check=True, cwd=temporary, capture_output=True)
            self.assertEqual(len(list(dest.glob('t*.csv'))), 14)
            self.assertEqual(len(list(dest.glob('f*.csv'))), 5)
            self.assertNotEqual(subprocess.run(cmd, cwd=temporary, capture_output=True).returncode, 0)
            self.assertEqual({p.name: p.read_bytes() for p in dest.iterdir()}, self.outputs)


if __name__ == '__main__':
    unittest.main()
