"""Saved native evidence controls; no test in this file executes Lean."""
from __future__ import annotations

import io
import json
from pathlib import Path
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_dev58_math_receipt as saved


def repack(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, raw in sorted(files.items()):
            archive.writestr(name, raw)
    return out.getvalue()


class SavedNativeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (saved.EVIDENCE / "DEV58_MATHEMATICS.json").read_bytes()
        cls.archive = (saved.EVIDENCE / "DEV58_MATHEMATICS.zip").read_bytes()
        with zipfile.ZipFile(io.BytesIO(cls.archive)) as archive:
            cls.files = {name: archive.read(name) for name in archive.namelist()}

    def mutated(self, mutate_result=None, mutate_files=None):
        result = json.loads(self.raw)
        files = dict(self.files)
        if mutate_files:
            mutate_files(files, result)
        if mutate_result:
            mutate_result(result)
        raw = json.dumps(result, indent=2, sort_keys=True).encode() + b"\n"
        files["result.json"] = raw
        return raw, repack(files)

    def test_pinned_archive_is_saved_evidence_only(self):
        result = saved.check_saved()
        self.assertIs(result["saved_evidence_verified"], True)
        self.assertIs(result["fresh_native_execution"], False)
        self.assertEqual(result["new_transport_named_reports"], 14)
        self.assertIs(result["admitted"], False)

    def test_boolean_exit_code_is_not_integer_zero(self):
        raw, archive = self.mutated(lambda r: r.update(native_exit_code=False))
        with self.assertRaisesRegex(ValueError, "successful native"):
            saved.validate_snapshot(raw, archive)

    def test_acceptance_flags_keep_boolean_type(self):
        raw, archive = self.mutated(lambda r: r.update(admitted=0))
        with self.assertRaisesRegex(ValueError, "metadata/source map"):
            saved.validate_snapshot(raw, archive)

    def test_duplicate_json_keys_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            saved.validate_snapshot(b'{"native":true,"native":false}', self.archive)

    def test_rehashed_false_axiom_report_is_rejected(self):
        def mutate(files, result):
            name = "FFBBPDev58/Transport.lean"
            path = "logs/" + name + ".log"
            files[path] = files[path].replace(b"does not depend on any axioms", b"depends on axioms: [sorryAx]", 1)
            next(r for r in result["compiled_modules"] if r["module"] == name)["output_sha256"] = saved.check.sha(files[path])
        raw, archive = self.mutated(mutate_files=mutate)
        with self.assertRaisesRegex(ValueError, "candidate named report differs"):
            saved.validate_snapshot(raw, archive)

    def test_rehashed_changed_kernel_type_is_rejected(self):
        def mutate(files, result):
            lines = files["candidate-native.jsonl"].decode().splitlines()
            for index, line in enumerate(lines):
                if line.startswith("FFBBP_ENV_ROW "):
                    row = json.loads(line[len("FFBBP_ENV_ROW "):])
                    if row["module"].startswith("FFBBP."):
                        row["type"] = "FORGED_KERNEL_TYPE"
                        lines[index] = "FFBBP_ENV_ROW " + json.dumps(row, separators=(",", ":"))
                        break
            files["candidate-native.jsonl"] = ("\n".join(lines) + "\n").encode()
            result["candidate_native_sha256"] = saved.check.sha(files["candidate-native.jsonl"])
        raw, archive = self.mutated(mutate_files=mutate)
        with self.assertRaisesRegex(ValueError, "native type/owner/kind/axiom mismatch"):
            saved.validate_snapshot(raw, archive)

    def test_missing_module_log_is_rejected(self):
        raw, archive = self.mutated(mutate_files=lambda files, _: files.pop("logs/FFBBPDev58/Transport.lean.log"))
        with self.assertRaisesRegex(ValueError, "unexpected archive paths"):
            saved.validate_snapshot(raw, archive)


if __name__ == "__main__":
    unittest.main()
