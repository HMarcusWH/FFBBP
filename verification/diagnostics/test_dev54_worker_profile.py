"""Preserve arithmetic dispatch without broadening the preparer's environment."""
from __future__ import annotations

import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'runtime/source'))
from ffbbp.u04_service import _worker_environment


class WorkerProfile(unittest.TestCase):
    def test_explicit_cpu_dispatch_preserved_and_unrelated_state_excluded(self):
        selected = {'OPENBLAS_CORETYPE': 'Haswell',
                    'NPY_DISABLE_CPU_FEATURES': 'AVX512F,AVX512CD,AVX512_SKX',
                    'MKL_CBWR': 'COMPATIBLE'}
        supplied = dict(selected, UNRELATED_ENV='not inherited',
                        PYTHONPATH='/unrelated/imports', LD_LIBRARY_PATH='/unrelated/libraries',
                        OPENBLAS_NUM_THREADS='8', OMP_NUM_THREADS='8', MKL_NUM_THREADS='8')
        with patch.dict(os.environ, supplied, clear=True):
            actual = _worker_environment()
            self.assertEqual(os.environ, supplied)
        for key, value in selected.items():
            self.assertEqual(actual[key], value)
        for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
            self.assertEqual(actual[key], '1')
        for key in ('UNRELATED_ENV', 'PYTHONPATH', 'LD_LIBRARY_PATH'):
            self.assertNotIn(key, actual)
        self.assertEqual(actual['PYTHONDONTWRITEBYTECODE'], '1')
        self.assertEqual(actual['HOME'], '/nonexistent')

    def test_no_cpu_selection_is_invented_when_coordinator_uses_defaults(self):
        with patch.dict(os.environ, {}, clear=True):
            actual = _worker_environment()
        for key in ('OPENBLAS_CORETYPE', 'NPY_DISABLE_CPU_FEATURES', 'MKL_CBWR'):
            self.assertNotIn(key, actual)
        self.assertEqual(set(actual), {'PATH', 'HOME', 'LANG', 'PYTHONDONTWRITEBYTECODE',
                                       'OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'})


if __name__ == '__main__':
    unittest.main()
