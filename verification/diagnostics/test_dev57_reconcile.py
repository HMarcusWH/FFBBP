"""Integrity controls for recorded DEV57 outcomes and exact census accounting."""
from __future__ import annotations

from collections import Counter
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import xml.etree.ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev57_reconcile as campaign


class ProcessRecordControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.module = 'tests/test_u06_gp_graph_contract.py'
        self.tag = self.module[:-3].replace('/', '.')
        self.identity = self.tag + '::test_gp_matches_numpy_direct_matrix_inverse_independent_implementation'
        self.row = self.make_record()

    def make_record(self, outcome='passed', code=0, valid=True):
        root = ET.Element('testsuites')
        suite = ET.SubElement(root, 'testsuite', tests='1', failures=str(int(outcome == 'failed')),
                              errors=str(int(outcome == 'error')), skipped=str(int(outcome == 'skipped')))
        case = ET.SubElement(suite, 'testcase', classname=self.tag,
                             name=self.identity.split('::', 1)[1])
        if outcome != 'passed':
            ET.SubElement(case, {'failed': 'failure', 'error': 'error', 'skipped': 'skipped'}[outcome],
                          message='synthetic unit control')
        raw = ET.tostring(root)
        collection = {'collected': [{'nodeid': self.module + '::' + self.identity.split('::', 1)[1],
                                     'identity': self.identity}], 'collection_errors': 0}
        payloads = {self.tag + '.log': b'Synthetic unit-test fixture, not a research run.\n',
                    self.tag + '.xml': raw,
                    self.tag + '.collection.json': campaign.sweep.canonical(collection)}
        for name, value in payloads.items():
            (self.folder / name).write_bytes(value)
        return {'module': self.module, 'returncode': code, 'timed_out': False,
                'source_unchanged': True, 'collection_errors': 0, 'receipt_valid': valid,
                'collected': collection['collected'], 'outcomes': campaign.sweep.junit(raw),
                'files': {name: campaign.sweep.sha(value) for name, value in payloads.items()}}

    def exported(self):
        return campaign.module_record(self.row, self.folder)

    def test_recorded_nonstandard_exit_is_retained_and_not_credited(self):
        self.row['returncode'] = 2
        self.row['receipt_valid'] = False
        result = self.exported()
        self.assertEqual(result['returncode'], 2)
        self.assertFalse(result['receipt_valid'])
        self.assertEqual(campaign.validate_module(result), {})

    def test_failed_process_is_valid_evidence_without_becoming_a_pass(self):
        self.row = self.make_record('failed', 1, True)
        result = self.exported()
        key = campaign.sweep.sha(self.identity.encode())
        self.assertEqual(campaign.validate_module(result), {key: 'failed'})
        groups, remaining = campaign.reconciliation_groups({key: {}}, {'record': {key: 'failed'}})
        self.assertEqual(groups, {'record': set()})
        self.assertEqual(remaining, {key})

    def test_boolean_process_fields_cannot_impersonate_integer_observations(self):
        result = self.exported()
        changes = {'returncode': False, 'timed_out': 0, 'source_unchanged': 1,
                   'receipt_valid': 1, 'collection_errors': False}
        for key, value in changes.items():
            altered = copy.deepcopy(result)
            altered[key] = value
            with self.subTest(field=key), self.assertRaisesRegex(ValueError, 'observation types'):
                campaign.validate_module(altered)

    def test_forged_process_validity_does_not_override_exit(self):
        result = self.exported()
        result['returncode'] = 2
        with self.assertRaisesRegex(ValueError, 'validity changed'):
            campaign.validate_module(result)

    def test_duplicate_and_wrong_module_identities_refused(self):
        result = self.exported()
        duplicate = copy.deepcopy(result)
        duplicate['collected'].append(duplicate['collected'][0])
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            campaign.validate_module(duplicate)
        replacement = 'tests.test_another::test_unrelated'
        result['outcomes'] = {replacement: 'passed'}
        result['collected'] = [replacement]
        with self.assertRaisesRegex(ValueError, 'wrong module identity'):
            campaign.validate_module(result)

    def test_raw_collection_substitution_and_changed_log_refused(self):
        path = self.folder / (self.tag + '.collection.json')
        path.write_text('{}\n')
        with self.assertRaisesRegex(ValueError, 'artifact changed'):
            self.exported()
        self.row = self.make_record()
        (self.folder / (self.tag + '.log')).write_bytes(b'different observation\n')
        with self.assertRaisesRegex(ValueError, 'artifact changed'):
            self.exported()

    def test_report_outcome_must_agree_with_raw_junit(self):
        self.row['outcomes'][self.identity]['outcome'] = 'failed'
        with self.assertRaisesRegex(ValueError, 'observations differ'):
            self.exported()

    def test_unknown_or_missing_artifact_bindings_refused(self):
        result = self.exported()
        result['raw_artifact_sha256']['unexpected.json'] = 'a' * 64
        with self.assertRaisesRegex(ValueError, 'unknown module artifact'):
            campaign.validate_module(result)
        result = self.exported()
        del result['raw_artifact_sha256'][self.tag + '.log']
        with self.assertRaisesRegex(ValueError, 'lacks raw artifacts'):
            campaign.validate_module(result)
        for name in ('', '.', '..', '../receipt.json'):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'artifact bindings'):
                campaign.artifact_hashes({name: 'a' * 64})

    def test_unknown_identity_cannot_silently_disappear_from_frozen_census(self):
        rows = campaign.restored.ledger()
        unknown = '0' * 64
        self.assertNotIn(unknown, rows)
        with self.assertRaisesRegex(ValueError, 'unknown identity'):
            campaign.reconciliation_groups(rows, {'unexpected': {unknown: 'passed'}})

    def test_repeated_observations_credit_first_pass_once(self):
        keys = list(campaign.restored.ledger())[:3]
        a, b, c = keys
        groups, remaining = campaign.reconciliation_groups(dict.fromkeys(keys, {}), {
            'first': {a: 'passed', b: 'failed'},
            'second': {a: 'passed', b: 'passed', c: 'skipped'}})
        self.assertEqual(groups, {'first': {a}, 'second': {b}})
        self.assertEqual(remaining, {c})


class CompletedExportControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(campaign.ARCHIVE) as archive:
            cls.original = {name: campaign.parse(archive.read(name)) for name in campaign.MEMBERS}
        cls.baseline = campaign.reconcile(cls.original)

    def test_actual_export_preserves_original_census_and_counterpart_boundary(self):
        result = campaign.check()
        self.assertEqual(result['frozen_identities'], 8028)
        self.assertEqual(result['individual_original_campaign_passes'],
                         8028 - sum(result['remaining_counts'].values()))
        self.assertEqual(result['remaining_counts']['common_owner'], 35)
        self.assertEqual(result['renewed_counterpart_results']['owner_refusal_counterparts_passed'], 35)
        self.assertEqual(result['renewed_counterpart_results']['historical_ledger_additional_passes'], 0)
        self.assertFalse(result['native_default_runtime_admission'])
        self.assertFalse(result['release_authorized'])
        additional = self.original['public.json']['additional_observations']
        self.assertEqual(result['additional_current_test_observations']['count'], len(additional))
        self.assertGreater(len(additional), 0)

    def test_archived_source_or_authority_promotion_refused(self):
        for name in campaign.MEMBERS:
            changed = copy.deepcopy(self.original)
            changed[name]['source_sha256'] = campaign.current.BASE_SOURCE_SHA256
            with self.subTest(source=name), self.assertRaisesRegex(ValueError, 'substituted campaign source'):
                campaign.reconcile(changed)
        for name in ('restored.json', 'custody.json', 'u06.json'):
            for authority in ('release_authorized', 'independent_acceptance'):
                changed = copy.deepcopy(self.original)
                changed[name][authority] = 0
                with self.subTest(record=name, field=authority), self.assertRaises(ValueError):
                    campaign.reconcile(changed)

    def test_boolean_legacy_and_custody_exits_refused(self):
        changed = copy.deepcopy(self.original)
        changed['restored.json']['legacy']['returncode'] = True
        with self.assertRaisesRegex(ValueError, 'legacy observation'):
            campaign.reconcile(changed)
        changed = copy.deepcopy(self.original)
        changed['custody.json']['exit_code'] = False
        with self.assertRaisesRegex(ValueError, 'custody receipt'):
            campaign.reconcile(changed)
        changed = copy.deepcopy(self.original)
        row = changed['restored.json']['modules']['tests/test_u01_branch_integration.py']
        row['observed_returncode'] = True
        with self.assertRaisesRegex(ValueError, 'recovered module mismatch'):
            campaign.reconcile(changed)

    def test_omitted_old_case_and_unreported_additional_case_refused(self):
        changed = copy.deepcopy(self.original)
        row = changed['public.json']['modules']['tests/test_u06_gp_graph_contract.py']
        case = next(iter(row['outcomes']))
        del row['outcomes'][case]
        row['collected'].remove(case)
        with self.assertRaisesRegex(ValueError, 'public module identity census'):
            campaign.reconcile(changed)
        changed = copy.deepcopy(self.original)
        changed['public.json']['additional_observations'].pop()
        with self.assertRaisesRegex(ValueError, 'additional current-source'):
            campaign.reconcile(changed)

    def test_guest_output_requires_exact_current_source_and_eighteen_identities(self):
        sys.path.insert(0, str(campaign.current.ROOT))
        from ci18 import verify
        source = verify.sha(verify.canonical(verify.sources(campaign.current.SOURCE)))
        good = {'passed': True, 'counts': {'passed': 18}, 'identities': 18,
                'source_sha256': source, 'plan_sha256': verify.PLAN,
                'release_authorized': False, 'acceptance_changed': False}
        with mock.patch.object(verify, 'aggregate', return_value=good) as aggregate:
            result = campaign.reconcile(self.original, Path('synthetic-guest-unit-control'))
        aggregate.assert_called_once_with(Path('synthetic-guest-unit-control'), campaign.current.SOURCE)
        self.assertEqual(result['individual_original_campaign_passes'],
                         self.baseline['individual_original_campaign_passes'] + 18)
        self.assertEqual(result['remaining_counts']['numerical_guests'], 0)
        for key, value in (('source_sha256', '0' * 64), ('identities', 17),
                           ('release_authorized', 0), ('acceptance_changed', True)):
            altered = {**good, key: value}
            with mock.patch.object(verify, 'aggregate', return_value=altered), \
                 self.subTest(field=key), self.assertRaisesRegex(ValueError, 'numerical guests failed'):
                campaign.reconcile(self.original, Path('synthetic-guest-unit-control'))

    def test_top_level_context_cannot_describe_another_owner(self):
        receipt = campaign.parse(campaign.RECEIPT.read_bytes())
        receipt['source_sha256'] = campaign.current.BASE_SOURCE_SHA256
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'receipt.json'
            path.write_bytes(campaign.sweep.canonical(receipt))
            with mock.patch.object(campaign, 'RECEIPT', path), \
                 self.assertRaisesRegex(ValueError, 'top-level source context'):
                campaign.check()


if __name__ == '__main__':
    unittest.main()
