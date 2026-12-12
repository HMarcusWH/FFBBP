"""Fresh computation is opt-in. The normal suite verifies the sealed replay data."""
import copy
import json
import unittest

from ffbbp.advance_precision import (MODEL, audit, check_bounds, check_inputs, sha, sources)
from scripts.advance_precision import RECORDS, run


class PrecisionReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = sources()
        cls.contract = json.loads((RECORDS/'precision_contract.json').read_bytes())
        cls.b15 = json.loads((RECORDS/'precision_b15.json').read_bytes())
        cls.mpfr = json.loads((RECORDS/'precision_mpfr.json').read_bytes())
        cls.decimal = json.loads((RECORDS/'precision_decimal.json').read_bytes())

    def test_scoped_successor(self):
        summary = run()
        self.assertEqual(summary,json.loads((RECORDS/'precision.json').read_bytes()))
        self.assertEqual(summary['b15_historical_decision'],'NO_GO_NOT_MET')
        self.assertEqual(summary['b16_disposition'],'CONDITIONAL_FINITE_WIDTHS_WITHIN_LIMITS')
        self.assertEqual(summary['model_digest'],MODEL)
        self.assertEqual(summary['binary64_parameter_and_edge_checks'],65)
        self.assertEqual(summary['per_route_leaves'],5832)
        self.assertFalse(summary['transfers_to_other_models'])

    def test_historical_and_successor_dispositions(self):
        self.assertEqual(self.b15['frozen_contract_sha256'],sha((RECORDS/'precision_contract.json').read_bytes()))
        self.assertEqual(self.b15['frozen_model_digest'],self.decimal['model_digest'])
        self.assertGreater(float(self.b15['evidence_interval_width']),.001)
        self.assertTrue(all(float(v)>1. for v in self.b15['posterior_mean_widths']))
        for result in [self.mpfr['numerical'],self.decimal]:
            self.assertEqual(len(check_bounds(self.contract,result)),4)

    def test_missing_detection_gain_no_longer_escapes(self):
        fingerprint = copy.deepcopy(self.mpfr['fingerprint'])
        fingerprint['gamma_detection'][1] = '0x1p-1'
        with self.assertRaisesRegex(ValueError,'fingerprint mismatch'):
            check_inputs(self.contract,fingerprint,self.files)

    def test_unhashed_prior_change_refused(self):
        c = copy.deepcopy(self.contract)
        c['gaussian_ar1_prior']['mean'] = .10000000000000002
        with self.assertRaisesRegex(ValueError,'fingerprint mismatch'):
            check_inputs(c,self.mpfr['fingerprint'],self.files)

    def test_width_budget_and_shape_refusal(self):
        row = self.mpfr['numerical']
        for values in [dict(evidence_interval=['0','0.001']),dict(evidence_interval=['0.0001','0.0012']),
                       dict(evidence_width='0'),dict(field_mean_intervals=[['0','2']]*3),
                       dict(field_mean_intervals=[['0','1']]),dict(field_mean_widths=[]),
                       dict(leaves=12001),dict(axis_cells=17),dict(leaves=5832.0)]:
            with self.assertRaises(ValueError):
                check_bounds(self.contract,{**row,**values})

    def test_modified_interior_result_refused(self):
        mutated = copy.deepcopy(self.mpfr)
        mutated['numerical']['tail_upper'] = '0'
        with self.assertRaisesRegex(ValueError,'replay differs'):
            audit(RECORDS,self.decimal,mutated)

    def test_saved_provenance_fields_bound(self):
        for field, value in [('compiler','UNRECORDED'), ('compiled_sha256','0'*64),
                             ('compiled_sha256','1'*64), ('mpfr_runtime','3.0.0')]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError,'provenance|toolchain'):
                audit(RECORDS,self.decimal,dict(self.mpfr,**{field:value}))
