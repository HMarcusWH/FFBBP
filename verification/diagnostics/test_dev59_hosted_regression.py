"""Controls for the narrow hosted missing-fixture reconciliation."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev59_hosted_regression as subject


class HostedAccountingControls(unittest.TestCase):
    def example(self, identity=None):
        identity = identity or subject.HOST_CONTEXT_IDENTITIES[0]
        key = subject.sweep.sha(identity.encode())
        module = subject.sweep.module_path(identity)
        xml = module.removesuffix(".py").replace("/", ".") + ".xml"
        change = dict(module=module, identity_sha256=key, previous="skipped", observed="failed")
        row = dict(module=module, receipt_valid=True, outcomes={identity: {
            "outcome": "failed", "detail": "FileNotFoundError: [Errno 2] No such file or directory: "
            "'/tmp/ffbbp-module-abc_123/source/" + subject.FIXTURE + "'"}}, files={xml: "a" * 64})
        frozen = {key: dict(historical_identity=identity, source_module=module, reason_key="HOST_QUALIFICATION")}
        cases = {identity: dict(outcome="passed", host_report_sha256="b" * 64, host_junit_sha256="c" * 64)}
        return change, row, frozen, {}, cases

    def test_exact_four_context_failures_remain_failed(self):
        for identity in subject.HOST_CONTEXT_IDENTITIES:
            with self.subTest(identity=identity):
                inputs = self.example(identity)
                result = subject.explain_change(*inputs)
                self.assertEqual(result["sweep_outcome_retained"], "failed")
                self.assertEqual(result["separate_host_outcome"], "passed")
                self.assertEqual(result["identity"], identity)
                self.assertEqual(inputs[1]["outcomes"][identity]["outcome"], "failed")

    def test_no_generic_failure_or_identity_exception(self):
        for field, value in (("previous", "passed"), ("previous", "failed"), ("observed", "error"),
                             ("module", "tests/other.py"), ("identity_sha256", "0" * 64)):
            args = self.example()
            args[0][field] = value
            self.assertIsNone(subject.explain_change(*args))
        for detail in ("AssertionError: incorrect output", "PermissionError: access denied",
                       "FileNotFoundError: [Errno 2] No such file or directory: '/tmp/other/source/" + subject.FIXTURE + "'",
                       "FileNotFoundError: [Errno 2] No such file or directory: '/tmp/ffbbp-module-x/source/other.json'"):
            args = self.example()
            next(iter(args[1]["outcomes"].values()))["detail"] = detail
            self.assertIsNone(subject.explain_change(*args))
        unrelated = self.example("tests.test_n33_namespace_broker::test_unrelated")
        self.assertIsNone(subject.explain_change(*unrelated))

    def test_missing_or_changed_prerequisites_cannot_qualify(self):
        for action in (lambda a: a[1].update(receipt_valid=False),
                       lambda a: next(iter(a[2].values())).update(reason_key="OTHER"),
                       lambda a: next(iter(a[2].values())).update(historical_identity="wrong"),
                       lambda a: a[3].update({subject.FIXTURE: "d" * 64}),
                       lambda a: a[4].clear(),
                       lambda a: next(iter(a[4].values())).update(outcome="failed")):
            args = self.example()
            action(args)
            self.assertIsNone(subject.explain_change(*args))

    def host_reports(self):
        context = dict(source_sha256="a" * 64, source_files=1693)
        def make(group, identities):
            return dict(group=group, **context, all_selected_passed=True,
                        cases=[dict(identity=k, outcome="passed", artifacts={"tests.xml": "b" * 64}) for k in identities])
        return context, [make("public", subject.host.PUBLIC_IDENTITIES), make("legacy", (subject.host.LEGACY_IDENTITY,))]

    def test_host_gate_calls_raw_validator_and_binds_report_bytes(self):
        context, reports = self.host_reports()
        with tempfile.TemporaryDirectory() as temp:
            paths = [Path(temp) / name for name in ("public.json", "legacy.json")]
            for path in paths:
                path.write_bytes(path.name.encode())
            with patch.object(subject.host, "validate_inputs") as pins, \
                    patch.object(subject.host, "validate_report", side_effect=reports) as raw:
                records, cases = subject.checked_hosts(paths, context)
                pins.assert_called_once_with()
                self.assertEqual(raw.call_count, 2)
                self.assertEqual(set(cases), set(subject.host.ALL_IDENTITIES))
                self.assertEqual(records["public"], subject.digest(paths[0]))

    def test_host_gate_rejects_missing_stale_duplicate_or_nonpassing_records(self):
        context, original = self.host_reports()
        with tempfile.TemporaryDirectory() as temp:
            paths = [Path(temp) / name for name in ("public.json", "legacy.json")]
            for path in paths:
                path.write_bytes(b"mock report")
            for action in (lambda r: r[0].update(source_sha256="wrong"),
                           lambda r: r[0].update(source_files=1692),
                           lambda r: r[1].update(group="public"),
                           lambda r: r[0].update(all_selected_passed=False),
                           lambda r: r[0]["cases"].pop(),
                           lambda r: r[0]["cases"][0].update(outcome="skipped"),
                           lambda r: r[0]["cases"].append(r[0]["cases"][0])):
                reports = copy.deepcopy(original)
                action(reports)
                with patch.object(subject.host, "validate_inputs"), \
                        patch.object(subject.host, "validate_report", side_effect=reports), self.assertRaises(ValueError):
                    subject.checked_hosts(paths, context)
            with patch.object(subject.host, "validate_inputs"), self.assertRaises(ValueError):
                subject.checked_hosts(paths[:1], context)
            with patch.object(subject.host, "validate_inputs"), \
                    patch.object(subject.host, "validate_report", side_effect=ValueError("raw artifact changed")), \
                    self.assertRaisesRegex(ValueError, "raw artifact changed"):
                subject.checked_hosts(paths, context)

    def saved(self):
        sizes = {"common_owner": 35, "other_owner": 4, "gp_profile": 2, "linux_host": 11, "numerical_guests": 18}
        pending = {name: [subject.sweep.sha(f"{name}:{i}".encode()) for i in range(size)] for name, size in sizes.items()}
        scopes = {name: dict.fromkeys(pending[name], "passed") for name in ("gp_profile", "linux_host", "numerical_guests")}
        scopes["gp_profile"].update({f"already-passed:{i}": "passed" for i in range(21)})
        return dict(frozen_identities=8028, current_distinct_original_passes=7958, remaining_identity_sha256=pending), scopes

    def test_disjoint_scope_credit_never_counts_existing_passes_twice(self):
        saved, scopes = self.saved()
        host_only = subject.qualified_union(saved, {"linux_host": scopes["linux_host"]})
        self.assertEqual(host_only["current_distinct_original_passes"], 7969)
        joined = subject.qualified_union(saved, scopes)
        self.assertEqual(joined["current_distinct_original_passes"], 7989)
        self.assertEqual(sum(joined["remaining_counts"].values()), 39)
        self.assertEqual(joined["additional_distinct_passes_by_context"], {"linux_host": 11, "gp_profile": 2, "numerical_guests": 18})
        self.assertFalse(joined["all_original_suites_passed"])

    def test_union_refuses_duplicate_pending_wrong_scope_missing_or_nonpass(self):
        saved, original = self.saved()
        for action in (lambda s: s["linux_host"].pop(next(iter(s["linux_host"]))),
                       lambda s: s["gp_profile"].update({saved["remaining_identity_sha256"]["common_owner"][0]: "passed"}),
                       lambda s: s["linux_host"].update({next(iter(s["linux_host"])): "failed"}),
                       lambda s: s.update(common_owner=dict.fromkeys(saved["remaining_identity_sha256"]["common_owner"], "passed"))):
            scopes = copy.deepcopy(original)
            action(scopes)
            with self.assertRaises(ValueError):
                subject.qualified_union(saved, scopes)
        saved["remaining_identity_sha256"]["other_owner"][0] = saved["remaining_identity_sha256"]["common_owner"][0]
        with self.assertRaises(ValueError):
            subject.qualified_union(saved, original)


if __name__ == "__main__":
    unittest.main()
