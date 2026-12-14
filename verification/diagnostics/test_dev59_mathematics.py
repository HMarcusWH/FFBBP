"""Mathematical edition integrity, saved evidence refusal, and exact witnesses."""
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
import unittest
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import dev59_mathematics as check
import dev59_math_receipt as saved
import dev59_math_correspondence as correspondence


class SourceIntegrity(unittest.TestCase):
    def test_isolated_edition_preserves_all_inherited_inputs(self):
        strict,candidate,extras,reports,metadata=check.edition()
        _,old_candidate,old_extras,old_reports,old_metadata=check.previous.edition()
        self.assertEqual(candidate,old_candidate)
        self.assertEqual({name:extras[name] for name in old_extras},old_extras)
        self.assertEqual({name:reports[name] for name in old_reports},old_reports)
        self.assertEqual(len(strict),51)
        self.assertEqual(metadata["candidate_modules"],58)
        self.assertEqual(metadata["inherited_source_map_sha256"],old_metadata["candidate_source_map_sha256"])
        self.assertEqual(sum(len(reports[f"FFBBPDev59/{name}.lean"].splitlines()) for name in check.MODULES),89)
        for field in ("admitted","strict_default_replaced","python_implementation_proved",
                      "continuous_model_certified","independent_acceptance","release_authorized"):
            self.assertIs(metadata[field],False)

    def test_changed_source_and_missing_expected_reports_refuse(self):
        for module in check.MODULES:
            raw=(check.ROOT/f"verification/diagnostics/Dev59{module}.lean.in").read_bytes()
            expected=(check.ROOT/f"verification/evidence/DEV59_{module.upper()}_EXPECTED.txt").read_bytes()
            check.checked_source(module,raw,expected)
            with self.assertRaisesRegex(ValueError,"changed DEV59 proof source"):
                check.checked_source(module,raw+b"\n",expected)
            for changed in (b"",expected+expected.splitlines(keepends=True)[0],
                            expected.replace(b"does not depend on any axioms",b"depends on axioms: [sorryAx]",1)):
                with self.assertRaisesRegex(ValueError,"changed expected DEV59 report"):
                    check.checked_source(module,raw,changed)

    def test_no_hidden_proof_holes_or_unreported_declarations(self):
        source=b"namespace FFBBP.Dev59Test\ntheorem sample : True := True.intro\nend FFBBP.Dev59Test\n"
        with self.assertRaisesRegex(ValueError,"named report"):
            check.named(source,"FFBBP.Dev59Test")
        with self.assertRaisesRegex(ValueError,"unadmitted proof construction"):
            check.named(source.replace(b"True.intro",b"by sorry"),"FFBBP.Dev59Test")

    def test_existing_candidate_type_axioms_and_direct_dependencies_are_fixed(self):
        rows=check.inherited_inventory()
        check.compare_previous(rows,deepcopy(rows))
        for field,value in (("type","FALSE_TYPE"),("axioms",["propext"]),
                            ("value_dependencies",["unreviewed"]),("unsafe",True),
                            ("module","FFBBP.Other")):
            changed=deepcopy(rows);changed[0][field]=value
            with self.assertRaisesRegex(ValueError,"candidate type/owner/kind/trust/dependency"):
                check.compare_previous(rows,changed)
        with self.assertRaisesRegex(ValueError,"missing, extra or duplicate"):
            check.compare_previous(rows,rows[:-1])


class PreservedExecution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(saved.EVIDENCE/"DEV59_MATHEMATICS.json").read_bytes()
        cls.archive=(saved.EVIDENCE/"DEV59_MATHEMATICS.zip").read_bytes()
        with zipfile.ZipFile(io.BytesIO(cls.archive)) as z:
            cls.files={item.filename:z.read(item) for item in z.infolist()}

    def changed(self,edit,remove=None):
        result=json.loads(self.raw)
        files=dict(self.files)
        edit(result,files)
        raw=json.dumps(result,sort_keys=True,indent=2).encode()+b"\n"
        files["result.json"]=raw
        if remove: del files[remove]
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,"w",compression=zipfile.ZIP_DEFLATED) as z:
            for name,data in sorted(files.items()): z.writestr(name,data)
        return raw,buffer.getvalue()

    def alter_row(self,predicate,field,value):
        def edit(result,files):
            lines=files["candidate-native.jsonl"].decode().splitlines()
            changed=False
            for i,line in enumerate(lines):
                if line.startswith("FFBBP_ENV_ROW "):
                    row=json.loads(line.split(" ",1)[1])
                    if predicate(row):
                        row[field]=value
                        lines[i]="FFBBP_ENV_ROW "+json.dumps(row,separators=(",",":"))
                        changed=True
                        break
            self.assertTrue(changed)
            files["candidate-native.jsonl"]=("\n".join(lines)+"\n").encode()
            result["candidate_native_sha256"]=check.sha(files["candidate-native.jsonl"])
        return edit

    def test_saved_execution_matches_all_sources_and_native_inventories(self):
        result=saved.check_saved()
        self.assertTrue(result["saved_evidence_verified"])
        self.assertFalse(result["fresh_native_execution"])
        self.assertEqual(result["new_named_reports"],89)
        self.assertTrue(result["inherited_candidate_constants_and_dependencies_equal"])

    def test_rehashed_inherited_type_change_is_refused(self):
        raw,archive=self.changed(self.alter_row(lambda row:row["module"].startswith("FFBBPDev58."),"type","FALSE"))
        with self.assertRaisesRegex(ValueError,"candidate type/owner/kind/trust/dependency"):
            saved.validate_snapshot(raw,archive)

    def test_new_generated_constant_with_axiom_is_refused(self):
        raw,archive=self.changed(self.alter_row(lambda row:row["name"]=="FFBBP.Dev59Composition.State.mk",
                                              "axioms",["propext"]))
        with self.assertRaisesRegex(ValueError,"unreviewed trust dependencies"):
            saved.validate_snapshot(raw,archive)

    def test_missing_module_log_is_refused(self):
        raw,archive=self.changed(lambda result,files:None,remove="logs/FFBBPDev59/Normalization.lean.log")
        with self.assertRaisesRegex(ValueError,"unexpected archive paths"):
            saved.validate_snapshot(raw,archive)

    def test_changed_axiom_report_is_refused_even_when_rehashed(self):
        def edit(result,files):
            name="FFBBPDev59/Contraction.lean"
            files["logs/"+name+".log"]=files["logs/"+name+".log"].replace(
                b"does not depend on any axioms",b"depends on axioms: [sorryAx]",1)
            for row in result["compiled_modules"]:
                if row["module"]==name: row["output_sha256"]=check.sha(files["logs/"+name+".log"])
        raw,archive=self.changed(edit)
        with self.assertRaisesRegex(ValueError,"candidate named report differs"):
            saved.validate_snapshot(raw,archive)

    def test_boolean_counts_and_false_execution_are_refused(self):
        for field,value in (("native_exit_code",False),("native",False),("new_native_constants",True),
                            ("inherited_candidate_constants_and_dependencies_equal",1)):
            raw,archive=self.changed(lambda result,files:result.__setitem__(field,value))
            with self.assertRaises(ValueError): saved.validate_snapshot(raw,archive)

    def test_execution_cannot_promote_edition_or_implementation_claims(self):
        for field in ("admitted","python_implementation_proved","independent_acceptance","release_authorized"):
            raw,archive=self.changed(lambda result,files:result.__setitem__(field,True))
            with self.assertRaisesRegex(ValueError,"metadata/source map differs"):
                saved.validate_snapshot(raw,archive)

    def test_duplicate_json_keys_are_refused(self):
        with self.assertRaisesRegex(ValueError,"duplicate JSON key"):
            saved.validate_snapshot(b'{"native":true,"native":true}',self.archive)


class ExactSemanticWitnesses(unittest.TestCase):
    def test_common_scale_and_actual_finite_target_witnesses(self):
        observed=correspondence.campaign()
        expected=json.loads((check.ROOT/"verification/evidence/DEV59_CORRESPONDENCE.json").read_bytes())
        self.assertEqual(observed,expected)
        self.assertEqual(observed["counts"],{"square_transition_cases":4096,"rectangular_transition_cases":256,
            "likelihood_target_cases":3159,"likelihood_floor_refusals":81,
            "outward_rounding_cases":2240,"normalizer_scale_cases":3})
        self.assertEqual(observed["mixed_history"],{"target_histories":128,"intermediate_marginals":896,
            "event_projections":768})
        self.assertFalse(observed["formal_python_equivalence"])


if __name__ == "__main__":
    unittest.main()
