"""Read-only comparison of five original owner archives with the frozen DEV59 map.

No private Python is imported or executed. No raw fixtures or journals are emitted.
"""
from __future__ import annotations

import argparse
from collections import Counter
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev55_recovery as recovery
import dev60_baseline as freeze
from dev55_recovery import digest, file_digest, parse, require

ARCHIVES = {
    "u01": "51b5db0d92ad75e42f092005cee8f3d74fede24e8df7d1c9ef0d2f22f66a8a92",
    "r91r2": "ec5a62e931fdc1b2f79dba5198c0b890c9bfaa9dfb4a8bbe67556b94f769eeee",
    "r92": "770128bef77aed2d03327ab1440a52bc89bd31c4ae218ea53ddbaa3462b3fc24",
    "r93": "b13cbbd36873dfda149488932367238da12e65fed1b15662688d15a314a3aa2d",
    "r6": recovery.R6_SHA,
}
BACKLOG = "release/FULL_BACKLOG_CANONICAL.json"
REGISTER = "release/P0_ACCEPTANCE_REGISTER.json"
GUARD = "tools/p0_release_coverage_guard.py"
B16 = "frozen/FFBBP_B16_JANOSSY_MPFR256_LOCAL_VERIFIED_2026-10-11.zip"
DRIVER = "scripts/e7_e3g_d18_freeze_all.sh"
U01_TEST = "tests/test_u01_branch_integration.py"
PORTED = "tests/test_d24bn_trace_order_regression.py"


def verify_guard(original, published):
    """Prove by structural equality that only private source locators disappeared."""
    before, after = parse(original[BACKLOG]), parse(published[BACKLOG])
    removed = Counter()
    for source in before["sources"]:
        for name in ("path", "url"):
            if name in source:
                removed[name] += 1
                del source[name]
    require(removed == {"path": 7, "url": 4} and freeze.canonical(before) == freeze.canonical(after),
            "programme change beyond the eleven private locators")
    old, new = (digest(t[BACKLOG]).encode() for t in (original, published))
    for path in (REGISTER, GUARD):
        require(original[path].count(old) == 1 and original[path].replace(old, new) == published[path],
                "non-pin change in " + path)
    return dict(removed)


def delta(expected, staged):
    changed = {key: [pin, staged.get(key)] for key, pin in expected.items() if staged.get(key) != pin}
    missing = len(expected.keys() - staged.keys())
    return {"paths": len(expected), "matched": len(expected) - len(changed),
            "different": len(changed) - missing, "missing": missing,
            "delta_sha256": digest(freeze.canonical(changed))}


def inspect(paths):
    require(paths.keys() == ARCHIVES.keys() and all(file_digest(p) == ARCHIVES[k] for k, p in paths.items()),
            "incorrect original archive")
    _, records, _ = freeze.saved()
    public = parse((freeze.DATA / "DEV59_SOURCE.json").read_bytes())
    # Use the same non-code supplement selection as dev59_replay.stage. Exclude
    # SQLite's six temporary WAL/SHM files, which have no original owner slots.
    with ZipFile(paths["r6"]) as z:
        prefix, files = recovery.verify_members(z, recovery.MANIFEST_SHA)
        extras = {k[7:]: v for k, v in files.items()
                  if k.startswith("source/") and k[7:] not in public and Path(k).suffix.lower() in
                  {".json", ".jsonl", ".sqlite", ".md", ".txt", ".log", ".xml", ".exit", ".pid", ".pdf"}}
        require(digest(freeze.canonical(extras)) == records["restored.json"]["supplement_sha256"],
                "wrong restored inputs")
        staged = public | extras
        r6_map = z.read(prefix + "records/programme_r93.json")
        r6_parent = z.read(prefix + "regression/legacy/fixtures/r91/evidence/R91_CHANGED_TREE_HASH_MAP.json")
    with ZipFile(paths["r91r2"]) as z:
        p91 = z.read("source/R91_CHANGED_TREE_HASH_MAP.json")
    with ZipFile(paths["r92"]) as z:
        require(p91 == r6_parent == z.read("evidence/R91_PARENT_SOURCE_HASH_MAP.json"), "R91 R2 lineage")
        p92 = z.read("evidence/R92_CHANGED_TREE_HASH_MAP.json")
    with ZipFile(paths["r93"]) as z:
        require(p92 == z.read("evidence/R92_PARENT_HASH_MAP.json") and
                r6_map == z.read("evidence/R93_CHANGED_SOURCE_HASH_MAP.json"), "R92/R93 lineage")
    a, b, c = map(parse, (p91, p92, r6_map))
    require((len(a), len(b), len(c)) == (2911, 2915, 2918) and a.items() < b.items() < c.items(),
            "changed R-series inheritance")
    coverage = recovery.owner_partition(c, files)
    require(coverage["unresolved"] == 0, "R93 incomplete")
    with ZipFile(paths["u01"]) as z:
        body = z.read("CANDIDATE_SOURCE.zip")
        owner = parse(z.read("CONTRACTS/CANDIDATE_FROZEN_SOURCE_MAP.json"))
        math = parse(z.read("CONTRACTS/R84_PARENT_SOURCE_MAP.json"))
        product = parse(z.read("CONTRACTS/C4B_PARENT_SOURCE_MAP.json"))
    with ZipFile(io.BytesIO(body)) as z:
        require(len(owner) == len(z.namelist()) == 2792 and
                all(digest(z.read(k)) == v for k, v in owner.items()) and owner[U01_TEST] == public[U01_TEST],
                "original U01 owner or test differs")
        for key, mapping in (("R84", math), ("C4B", product)):
            path = "release/U01_PARENT_" + key + "_SOURCE_MAP.json"
            require(mapping == parse(z.read(path)) and staged[path] == owner[path], "U01 map substitution")
        require(set(a) - staged.keys() == set(math) - staged.keys() == {DRIVER} and
                math[DRIVER] == a[DRIVER] == owner[DRIVER] == files["source/" + DRIVER] ==
                file_digest(freeze.OUT / (Path(DRIVER).name + ".in")), "missing path or driver substitution")
        public_b16 = freeze.ROOT / "runtime/source" / B16
        require(file_digest(public_b16) == public[B16], "wrong public B16 archive")
        with ZipFile(io.BytesIO(z.read(B16))) as private, ZipFile(public_b16) as released:
            require(len(released.namelist()) == len(set(released.namelist())) == 47 and
                    len(private.namelist()) == 48 and
                    set(private.namelist()) - set(released.namelist()) == {"FFBBP_B16_JANOSSY_MPFR256/src/mpfr_b16"}
                    and all(private.read(k) == released.read(k) for k in released.namelist()),
                    "B16 archive member difference")
        original = {p: z.read(p) for p in (BACKLOG, REGISTER, GUARD)}
        published = {p: (freeze.ROOT / "runtime/source" / p).read_bytes() for p in original}
        require(all(digest(raw) == public[p] for p, raw in published.items()), "not the DEV59 public guard")
        removed = verify_guard(original, published)
        # Reproduce the one import adaptation explicitly allowed by the original assertion.
        adapter = z.read(PORTED).replace(
            b"from tools.verify_d24bn_issued_context import CASES, check_one, Reject",
            b"from tools.verify_d24bn_independent import CASES, check_one, Reject")
        require(owner[PORTED] == staged[PORTED] and digest(adapter) == product[PORTED], "U01 port differs")
    extra = {p: product[p] for p in product.keys() - math.keys()}
    require(len(math) == 2724 and len(extra) == 62 and math.items() < owner.items()
            and all(owner[p] == val for p, val in extra.items() if p != PORTED), "U01 original maps")
    conflict = "tools/verify_d24bn_independent.py"
    require({k for k in math.keys() & product.keys() if math[k] != product[k]} == {conflict}
            and staged[conflict] == owner[conflict] == math[conflict], "conflict winner")
    extra[PORTED] = owner[PORTED]
    return {"schema": "FFBBP_DEV60_OWNER_MAP_COMPARISON_V1", "archives_sha256": ARCHIVES,
            "source_sha256": freeze.SOURCE, "supplement_count": len(extras), "r93_recovered": coverage,
            "r91_r2_map_sha256": digest(p91), "r92_map_sha256": digest(p92), "r93_map_sha256": digest(r6_map),
            "u01_source_zip_sha256": digest(body), "u01_paths": len(owner), "u01_test_sha256": owner[U01_TEST],
            "only_absent_parent_path": DRIVER, "restored_template_sha256": owner[DRIVER],
            "b16_shared_members_equal": 47, "b16_original_executable_included": False,
            "original_conflict_winner_preserved": True,
            "r84": delta(math, staged), "product_additions_after_allowed_port": delta(extra, staged),
            "r91_parent": delta(a, staged), "r93": delta(c, staged), "backlog_removed_locators": removed,
            "register_and_guard_change_only_backlog_pin": True,
            "programme_acceptance_changed": False, "original_comparisons_reclassified": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ARCHIVES:
        parser.add_argument("--" + key, type=Path, required=True)
    observed = inspect(vars(parser.parse_args()))
    require(freeze.canonical(observed) == (freeze.OUT / "owner-maps.json").read_bytes(), "owner maps differ")
    print(json.dumps(observed, sort_keys=True))
