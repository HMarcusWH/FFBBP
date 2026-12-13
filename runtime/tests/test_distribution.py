"""Private installation inputs and the fast CLI import path."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import unittest

import ffbbp
from ffbbp import p1_c2_contracts
from ffbbp._resources import data_file

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'source'


class Distribution(unittest.TestCase):
    def test_api_and_version(self):
        meta = tomllib.loads((SOURCE / 'pyproject.toml').read_text())
        self.assertEqual(ffbbp.__version__, meta['project']['version'])
        self.assertEqual(set(meta['project']['scripts']), {'ffbbp', 'ffbbp-journal'})
        for symbol in ffbbp.__all__:
            self.assertIsNotNone(getattr(ffbbp, symbol))
        with self.assertRaises(AttributeError):
            getattr(ffbbp, 'no_such_export')

    def test_help_before_scientific_imports(self):
        program = '''
import sys
sys.path.insert(0,sys.argv[1])
from ffbbp.cli import main
try:
    main(['--help'])
except SystemExit as exc:
    if exc.code != 0:
        raise
else:
    raise ValueError('help did not exit')
if {'numpy','scipy','ffbbp.runtime','ffbbp.field'}.intersection(sys.modules):
    raise ValueError('numeric modules loaded for parser help')
'''
        result = subprocess.run([sys.executable, '-I', '-B', '-c', program, str(SOURCE)],
                                text=True, capture_output=True, timeout=30, check=True)
        self.assertIn('epoch-demo', result.stdout)

    def test_c2_and_fixture_bytes(self):
        portfolio = data_file('release/P1_C2_PORTFOLIO_CONTRACT.json')
        self.assertEqual(json.loads(portfolio.read_bytes()), p1_c2_contracts.build_portfolio())
        policy = json.loads(data_file(
            'release/P1_R92_AUTHENTICATED_SYNTHETIC_SERVICE_POLICY_V1.json').read_bytes())
        for name, pin in [('science_r83_fixture.json', 'fixture_sha256'),
                          ('R88_FROZEN_PROTOCOL.json', 'source_protocol_sha256')]:
            data = (SOURCE / 'runtime_fixtures' / name).read_bytes()
            self.assertEqual(data_file('records/' + name).read_bytes(), data)
            self.assertEqual(hashlib.sha256(data).hexdigest(), policy[pin])

    def test_resource_paths_are_relative_and_scoped(self):
        for name in ('', 'release', '../x', '/release/path', 'records/../path',
                     'release//path', 'unknown/x', 'records/a\\b'):
            with self.assertRaises(ValueError):
                data_file(name)
        with self.assertRaises(FileNotFoundError):
            data_file('records/does-not-exist.json')
