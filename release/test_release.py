"""Small standard-library regression tests for the publication gate."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_release as review
from distribution import check_dependency_files
from inventory import BASE, canonical, digest, get, inventories, parse, read


class Candidate(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bundle = self.root / "example.zip"
        self.files = {"review/data.txt": b"record"}
        self.files[review.MANIFEST] = canonical({"review/data.txt": digest(b"record")})

    def test_pinned_dependencies(self):
        records = inventories()
        self.assertEqual(len(records["packages"]), 42)
        self.assertEqual(sum(f["cold_install"] for f in records["packages"].values()), 28)
        self.assertEqual(sum(f["notice_files_matched"] for f in records["packages"].values()), 114)
        self.assertEqual(sum(f["binary_files_matched"] for f in records["packages"].values()), 184)
        self.assertEqual({k: len(v["pins"]) for k, v in records["workers"].items()
                          if "pins" in v}, {"optional_cpu": 40, "native_research": 43})

    def test_installed_files_must_match_sbom_and_original_notices(self):
        sbom = get("release/RELEASE_SBOM.json")
        with self.assertRaisesRegex(ValueError, "Different installed dependencies"):
            check_dependency_files({}, sbom)
        with self.assertRaisesRegex(ValueError, "SBOM file inventory differs"):
            check_dependency_files({c["name"]: {} for c in sbom["components"]}, sbom)

    def test_rebuild_is_deterministic_and_contents_are_read_back(self):
        raw = review.canonical_zip(self.files)
        self.assertEqual(raw, review.canonical_zip(dict(reversed(self.files.items()))))
        self.bundle.write_bytes(raw)
        review.verify_zip(self.bundle, self.files)

    def test_altered_member_even_with_updated_self_hash(self):
        forged = {"review/data.txt": b"x", review.MANIFEST: canonical({"review/data.txt": digest(b"x")})}
        self.bundle.write_bytes(review.canonical_zip(forged))
        with self.assertRaises(ValueError):
            review.verify_zip(self.bundle, self.files)

    def test_archive_selection_is_closed(self):
        for other in ({"unexpected.txt": b"x"}, {"../extra": b"x"}, {"extra.pdf": b"x"}):
            self.bundle.write_bytes(review.canonical_zip(self.files | other))
            with self.assertRaises(ValueError):
                review.verify_zip(self.bundle, self.files)
        self.assertFalse((self.root / "extra").exists())

    def test_trailing_data_or_missing_manifest_is_rejected(self):
        for raw in (review.canonical_zip(self.files) + b"x", review.canonical_zip({"review/data.txt": b"record"})):
            self.bundle.write_bytes(raw)
            with self.assertRaises(ValueError):
                review.verify_zip(self.bundle, self.files)

    def test_changed_files_and_links_fail_after_extraction(self):
        value = self.root / "result"
        value.write_bytes(b"bad")
        with self.assertRaises(ValueError):
            review.verify_directory(self.root, {"result": b"ok"})
        link = self.root / "alias"
        link.symlink_to(value)
        with self.assertRaises(ValueError):
            read(self.root, "alias")

    def test_missing_and_duplicate_fields(self):
        with self.assertRaises(ValueError):
            parse(b'{"release_authorized": false, "release_authorized": true}')
        with self.assertRaises(ValueError):
            review.verify_directory(self.root, self.files)

    def test_no_license_or_release_can_be_inferred(self):
        rights, scope = [get("release/" + k) for k in reversed(review.SCOPE)]
        review.guard_decisions(rights, scope)
        for key, value in (("project_license", "unselected"), ("redistribution_approved", True),
                           ("release_authorized", True), ("independent_acceptance", True)):
            with self.assertRaises(ValueError):
                review.guard_decisions(rights | {key: value}, scope)
        changed = deepcopy(rights)
        changed["categories"].pop("models")
        with self.assertRaises(ValueError):
            review.guard_decisions(changed, scope)

    def test_requirement_and_claim_decisions_stay_open(self):
        common = dict(source_revision=BASE, independent_acceptances=0, release_authorized=False)
        rows = [dict(id=code, status="OPEN_UNQUALIFIED", independent_acceptance=False,
                     subtasks=list(range(5))) for code in sorted(review.IDS)]
        claims = common | {"claims": [dict(id="sample", sources=["sample"],
                                           limitation="test only", independent_acceptance=False)]}
        req = common | {"requirements": rows}
        summary = common | dict(claims=1, requirements=74, open=74, subtasks=370)
        review.admission(claims, req, summary)
        with self.assertRaises(ValueError):
            review.admission(claims, req | {"requirements": rows[:-1]}, summary)
        rows[0]["status"] = "ACCEPTED"
        with self.assertRaises(ValueError):
            review.admission(claims, req, summary)
        rows[0]["status"] = "OPEN_UNQUALIFIED"
        claims["claims"][0]["independent_acceptance"] = True
        with self.assertRaises(ValueError):
            review.admission(claims, req, summary)


if __name__ == "__main__":
    unittest.main()
