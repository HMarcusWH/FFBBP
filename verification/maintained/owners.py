"""Public owner projections and reissued legacy obligations for issue 70."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent / folder) for folder in ("diagnostics", "dev61", "maintenance")]
import dev54_custody as custody
import dev54_regression as sweep
from archives import r92
import ffbbp_maintenance as maintenance

U01 = "tests/test_u01_branch_integration.py"
BYTE = "tests/test_u08c_bytetrack.py"
LEGACY = "r92/tests"
CUSTODY = "r93_overlay/tests/test_r93_custody.py"
MAP = HERE / "owners.json"
TRACE = "tests/test_d24bn_trace_order_regression.py"
CONFLICT = "tools/verify_d24bn_independent.py"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def baseline():
    path = HERE.parent / "dev60/baseline/owner-maps.json"
    require(sweep.sha(path.read_bytes()) == "d9a90921f95136cc0fb39aa1a11fe53781eaba386ca5d5521df867e011dfa659",
            "DEV60 comparison drift")
    return json.loads(path.read_bytes())


def project(archive, source):
    """Optional private cross-check. Emit no private members or source paths."""
    base = baseline()
    require(sha256(archive.read_bytes()).hexdigest() == base["archives_sha256"]["r6"], "wrong R6 archive")
    with zipfile.ZipFile(archive) as z:
        def read(name):
            return z.read(next(p for p in z.namelist() if p.endswith("/" + name)))

        math = json.loads(read("source/release/U01_PARENT_R84_SOURCE_MAP.json"))
        product = json.loads(read("source/release/U01_PARENT_C4B_SOURCE_MAP.json"))
        parent = read("regression/legacy/fixtures/r91/evidence/R91_CHANGED_TREE_HASH_MAP.json")
    require(sweep.sha(parent) == base["r91_r2_map_sha256"], "R91 parent mismatch")
    require({p for p in math.keys() & product.keys() if math[p] != product[p]} == {CONFLICT}, "conflict drift")
    files = sweep.inventory(source)
    result = {"original_trace": product[TRACE], "math_owner": math[CONFLICT], "product_owner": product[CONFLICT]}
    for key, paths, count in (("r84", set(math), 2724), ("product", product.keys() - math.keys(), 62),
                              ("r91", set(json.loads(parent)), 2911)):
        require(len(paths) == count, "parent changed")
        # Closed intervals in the sorted, locked maintenance manifest.
        ranges = []
        for i, name in enumerate(sorted(files)):
            if name in paths:
                if not ranges or ranges[-1][1] + 1 != i:
                    ranges.append([i, i])
                else:
                    ranges[-1][1] = i
        subset = {name: files[name] for name in paths & files.keys()}
        result[key] = dict(ranges=ranges, public=len(subset), parent=count, sha256=sweep.sha(sweep.canonical(subset)))
    return result


def view(source, key):
    spec = json.loads(MAP.read_bytes())[key]
    files = sweep.inventory(source)
    names = sorted(files)
    subset = {names[i]: files[names[i]] for lo, hi in spec["ranges"] for i in range(lo, hi + 1)}
    require(len(subset) == spec["public"] and sweep.sha(sweep.canonical(subset)) == spec["sha256"],
            "incorrect public projection " + key)
    return subset


def change(path, old, new):
    path.write_text(r92.replace_once(path.read_text(), old, new))


def prepare_legacy(source, work):
    # This independent derivation rejects changes beyond the R91 matrix pin.
    before = ROOT / "runtime/source"
    projected = r92.replace_once((before / r92.POLICY).read_bytes(),
                                 sweep.sha((before / r92.MATRIX).read_bytes()).encode(),
                                 sweep.sha((source / r92.MATRIX).read_bytes()).encode())
    require(projected == (source / r92.POLICY).read_bytes(), "R92 policy changed beyond matrix")
    for path, digest in r92.FILES.items():
        require(sweep.sha((r92.FIXTURES / path).read_bytes()) == digest, "R92 fixture drift")
    shutil.copytree(r92.FIXTURES / "r93", work / "r93", dirs_exist_ok=True)
    change(work / r92.CONSUMER, sweep.sha((before / r92.POLICY).read_bytes()), sweep.sha(projected))
    (work / "r93").rename(work / "r92")
    shutil.copytree(source, work / "r92/source")
    for folder in ("r90", "r85"):
        shutil.copytree(r92.FIXTURES / folder, work / folder, dirs_exist_ok=True)
    (work / "r90/protocol").mkdir()
    shutil.copyfile(source / "ffbbp/r90_native_contract.json", work / "r90/protocol/R90_FROZEN_PROTOCOL.json")
    tests = work / LEGACY
    (work / "public-r91.json").write_bytes(sweep.canonical(view(source, "r91")))
    change(tests / "test_r92.py", "ROOT/'r91/evidence/R91_CHANGED_TREE_HASH_MAP.json'", "ROOT/'public-r91.json'")
    change(tests / "test_r92.py", "self.assertEqual(len(m),2911)", "self.assertEqual(len(m),1646)")
    change(tests / "test_r92.py", "hashlib.sha256(P90.read_bytes()).hexdigest()", repr(baseline()["r91_r2_map_sha256"]))
    for call, reason in (("self.independent()", "COMMITTED_HEAD"), ("IND.replay(self.s.path,p,PROTO,POL)", "MODEL_FIXTURE_PIN")):
        change(tests / "test_r92_independent.py", "with self.assertRaises(ValueError):" + call,
               "with self.assertRaisesRegex(ValueError,'^R92_CONSUMER_" + reason + "$'):" + call)
    return dict(FFBBP_R92_PARENT_WORK_ROOT=str(work), NO_PROXY="localhost,127.0.0.1")


def prepare_custody(work):
    ref = work / "reference"
    ref.mkdir()
    for path, digest in custody.PINS.items():
        target = work / CUSTODY if path == custody.TEST else ref / Path(path).name
        target.parent.mkdir(parents=True, exist_ok=True)
        require(sweep.sha((ROOT / path).read_bytes()) == digest, "custody fixture drift")
        shutil.copyfile(ROOT / path, target)
    return dict(FFBBP_R93_ROOT=str(work / "source"), FFBBP_R93_REFERENCE=str(ref))


def prepare_byte(stage):
    # Prove root lookup succeeds first. No vendor library is loaded in this test.
    from native import admission
    test = stage / BYTE
    test.write_bytes(admission.revised_test(test.read_bytes()))
    change(test, "def test_admission_missing_root(monkeypatch):", """def test_admission_missing_root(monkeypatch, tmp_path):
    monkeypatch.setenv('U08C_NATIVE_PROCESS', '1')
    for key in ('BYTETRACK', 'LAP', 'THOP', 'BBOX'):
        root = tmp_path / key
        root.mkdir()
        monkeypatch.setenv('U08C_' + key + '_ROOT', str(root))""")
    change(test, "with pytest.raises(Refusal):admit_bytetrack(allow_native_research=v)",
           "with pytest.raises(Refusal, match='^U08C_EXPLICIT_NATIVE_RESEARCH_ADMISSION$'):admit_bytetrack(allow_native_research=v)")
    change(test, "with pytest.raises(Refusal):admit_bytetrack(allow_native_research=True)",
           "with pytest.raises(Refusal, match='^U08C_DEDICATED_SEQUENTIAL_PROCESS_REQUIRED$'):admit_bytetrack(allow_native_research=True)")
    change(test, "def test_admission_refuses_background_thread():", """def test_admission_refuses_background_thread(monkeypatch):
    monkeypatch.setenv('U08C_NATIVE_PROCESS', '1')""")


def prepare_u01(stage, source):
    import history
    history.prepare(stage, U01)
    test = stage / U01
    pins = json.loads(MAP.read_text())
    for name in ("r84", "product"):
        (stage.parent / (name + ".json")).write_bytes(sweep.canonical(view(source, name)))
    original = test.read_text()

    def section(start, end, body):
        a = original.index(start)
        b = original.index(end, a)
        change(test, original[a:b], body + "\n\n\n")

    section("MATH =", "def sha", f"""PARENT = Path({str(source)!r})
MATH = json.loads((ROOT.parent / 'r84.json').read_bytes())
PRODUCT = json.loads((ROOT.parent / 'product.json').read_bytes())""")
    section("    assert len(MATH)", "def test_model_registries", f"""    assert len(MATH) == 1494
    assert all(sha(PARENT / path) == expected for path, expected in MATH.items())


def test_all_62_product_additions_are_exact_and_conflict_is_explicit():
    assert len(PRODUCT) == 54 and PRODUCT.keys().isdisjoint(MATH)
    assert all(sha(PARENT / path) == expected for path, expected in PRODUCT.items())
    original = (PARENT / '{TRACE}').read_text().replace(
        'from tools.verify_d24bn_issued_context import CASES, check_one, Reject',
        'from tools.verify_d24bn_independent import CASES, check_one, Reject')
    assert hashlib.sha256(original.encode()).hexdigest() == '{pins["original_trace"]}'
    assert MATH['{CONFLICT}'] == '{pins["math_owner"]}'
    assert MATH['{CONFLICT}'] != '{pins["product_owner"]}'
    assert sha(PARENT / 'tools/verify_d24bn_issued_context.py') == '3d3eb6ffe5e41c01d105500d111e649ae5d985588e73b1039801b0083f080298'


def test_canonical_backlog_acceptance_and_release_guard_are_unchanged():
    for path in ('release/FULL_BACKLOG_CANONICAL.json',
                 'release/P0_ACCEPTANCE_REGISTER.json', 'tools/p0_release_coverage_guard.py'):
        assert sha(ROOT / path) == MATH[path]""")
    change(test, "    assert LEDGER['cross_profile_fusion'] is False",
           "    assert current['programme_release'] == 'DENY_FULL_RELEASE'")
    section("    current = LEDGER", "from tools.verify_d24bn_issued_context import check_one as", """    from ffbbp_research_reference.p1p2_r84_mixture_bounds import propagate
    from ffbbp import p1p2_r81_dispatch as D
    from ffbbp.p1_c3_service import PROFILE
    fixture = ROOT / 'research_cases/R84_R80_CASE_02_THREE_ORIGINS_CONDITIONAL_UPSTREAM.json'
    current = propagate(json.loads(fixture.read_bytes()), maximum_width=.01)
    assert current['qualification'] == 'CONDITIONAL_DOWNSTREAM_BOUNDS_ONLY'
    assert current['upstream_gaussian_conditioning_certified'] is False
    assert current['upstream_origin_mass_certified'] is False
    assert current['complete_hgco_error_certified'] is False
    assert PROFILE not in {p['profile_id'] for p in D.capabilities()['profiles']}
    assert current['programme_release'] == 'DENY_FULL_RELEASE'""")
    change(test, "    with pytest.raises(Refusal):", """    code = 'C3_CLAIM_PROMOTION_REFUSED' if field == 'claim_scope' else 'C3_REAL_OR_UNADMITTED_SOURCE_REFUSED'
    with pytest.raises(Refusal, match='^' + code + '$'):""")
    change(test, "    with pytest.raises(ValueError):", "    with pytest.raises(ValueError, match='^C4B_CGROUP_V2_MOUNT_MISSING$'):")
    for reason in ("source instruction owner bytes replaced or claim forged", "missing source math probes"):
        test.write_text(test.read_text().replace("with pytest.raises(Reject):",
                                                  f"with pytest.raises(Reject, match='^{reason}$'):", 1))


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "source"
        maintenance.materialize(path)
        require(project(Path(sys.argv[1]), path) == json.loads(MAP.read_text()), "owner projection drift")
        print("Verified R6 and all three public projections.")
