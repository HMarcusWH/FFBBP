"""Reissue numerical witnesses in a disposable, locked maintenance tree.

The module sweep uses an expectation constructed without executing a producer.
--verify separately regenerates all seven certificates and independent reviews,
compares every byte, and observes the exact causes of the negative controls.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "maintenance"), str(HERE.parent / "dev61")]
import cert_profiles
import ffbbp_maintenance as maintenance
from certificates import replay
import successors

require = replay.require
N21, N22 = replay.successor.MODULES[:2]
N24 = "tests/test_b017_n24_count_composition.py"
D18 = "tests/test_e7_e3g_d18_initial_pair_extinct.py"
R4 = "tests/test_p1p2_r4_calibration.py"
R83 = "tests/test_p1p2_r83_scalar_interval.py"
GROUP_SOURCES = (
    "ffbbp/interacting_group.py", "ffbbp/variable_group.py",
    "ffbbp/continuous_influence.py", "ffbbp/multisensor_group.py",
)
# These two producers bind the live group implementation and a distinct
# collection of archived mathematical inputs, outside the N15–N23 replay.
GROUP_CHECKS = {
    "tests/test_b017_build3h_common_law.py": (
        "tools/verify_b017_build3h_independent.py",
        ("evidence/b017_build3h_stage/BUILD3H_COMMON_INDEX_LAW.json",),
    ),
    "tests/test_b017_n25_normalized_continuum.py": (
        "tools/verify_b017_n25_independent.py",
        ("evidence/b017_n25/N25_NORMALIZED_CONTINUUM_CERTIFICATE.json",
         "evidence/b017_n25/N25_INDEPENDENT_NORMALIZATION_REVIEW.json"),
    ),
}
MODULES = frozenset((*replay.history.MODULES, *GROUP_CHECKS, N21, N22, N24, D18,
                     successors.R1, R4, successors.R5, R83))


def inventories(stage):
    """Require the complete corrected file map before any test-only changes."""
    require(not stage.resolve().is_relative_to(replay.ROOT), "need an external stage")
    lock = json.loads(maintenance.LOCK.read_bytes())
    active = replay.history.inventory(stage)
    require(replay.source_hash(active) == lock["source_sha256"], "incorrect maintenance source")
    return replay.inputs()[1], active


def allowed_rebinding(module: str, path: str, original: bytes, changed: bytes) -> bool:
    """Only these producer pins can differ from the corrected runtime."""
    if module in replay.history.MODULES:
        producers = replay.history.MODULES
    elif module in (N21, N22):
        producers = (N21,) if module == N21 else (N21, N22)
    elif module == N24 or module in GROUP_CHECKS:
        producers = (module,)
    else:
        return False
    if path not in {"ffbbp/" + name.removeprefix("tests/test_") for name in producers}:
        return False
    pins = json.loads((HERE / "certificates/producers.json").read_bytes())
    normalize = replay.original.normalized_ast
    return (replay.sha(changed) == pins[path] and original == (replay.SOURCE / path).read_bytes()
            and normalize(original) == normalize(changed))


def rebind(raw, bindings):
    """Allow only quoted SHA substitutions, with a second AST check on programs."""
    result, changes = replay.original.derive(raw, bindings)
    require(changes and result != raw, "missing source dependency")
    bindings[replay.sha(raw)] = replay.sha(result)
    return result


def metadata(raw, bindings):
    def replace(match):
        digest = match[1].decode()
        return b'"' + bindings.get(digest, digest).encode() + b'"'

    return re.sub(rb'"([0-9a-f]{64})"', replace, raw)


def expected_chain(baseline, active):
    # DEV61 projects the frozen DEV57 witness onto the selected interpreter.
    # Update the numerical and group source identities in dependency order.
    witnesses = replay.projected_witnesses(platform.python_version())
    bindings = {baseline[path]: active[path] for path in (
        "ffbbp/common.py", "ffbbp/finite_extent_reference.py",
        "ffbbp/gaussian_multisensor_reference.py", *GROUP_SOURCES,
    )}
    expected = {}
    for label, producer, checker, _, cert, review in replay.STEPS:
        for path in ("ffbbp/" + producer + ".py", "tools/" + checker + ".py"):
            expected[path] = rebind(witnesses[path], bindings)
        path = "evidence/" + cert
        expected[path] = metadata(witnesses[path], bindings)
        bindings[replay.sha(witnesses[path])] = replay.sha(expected[path])
        key = label + ".review.json"
        expected[key] = metadata(witnesses[key], bindings)
        if review:
            expected["evidence/" + review] = expected[key]
    require(expected.keys() == witnesses.keys(), "incomplete projection")
    return expected


def verify(tmp):
    stage = tmp / "source"
    maintenance.materialize(stage)
    baseline, active = inventories(stage)
    expected = expected_chain(baseline, active)
    env = replay.original.clean_environment()
    env["TMPDIR"] = str(tmp)
    env["OPENBLAS_CORETYPE"] = os.environ.get("OPENBLAS_CORETYPE", "Haswell")
    if "NPY_DISABLE_CPU_FEATURES" in os.environ:
        env["NPY_DISABLE_CPU_FEATURES"] = os.environ["NPY_DISABLE_CPU_FEATURES"]
    outputs = {}
    for label, producer, checker, _, cert, review in replay.STEPS:
        for path in ("ffbbp/" + producer + ".py", "tools/" + checker + ".py"):
            (stage / path).write_bytes(expected[path])
        (stage / "evidence" / cert).unlink()
        if review:
            (stage / "evidence" / review).unlink()
        output = tmp / (label + ".review.json")
        for mode, target, key in (("produce", stage / "evidence" / cert, "evidence/" + cert),
                                  ("review", output, output.name)):
            subprocess.run([*replay.COMMAND, "--child", label, "--mode", mode, "--out", str(output)],
                           cwd=stage, env=env, check=True, timeout=1200, stdout=sys.stderr)
            require(target.read_bytes() == expected[key], "arithmetic or metadata drift: " + key)
            outputs[key] = replay.digest(target)
    derived = {name: replay.sha(raw) for name, raw in expected.items() if "/" in name}
    require(replay.history.inventory(stage) == active | derived, "unreviewed staged change")
    subprocess.run([*replay.COMMAND, "--trace", "--out", str(tmp)],
                   cwd=stage, env=env, check=True, timeout=1800, stdout=sys.stderr)
    stats = replay.check_observations((tmp / "tests.xml").read_bytes(),
                                      json.loads((tmp / "refusals.json").read_bytes()))
    require(replay.history.inventory(stage) == active | derived and
            replay.history.inventory(replay.SOURCE) == baseline, "source changed during replay")
    return {"output_sha256": outputs, "source_sha256": replay.source_hash(active), "staged_sha256": replay.source_hash(active | derived),
            "positive_arithmetic_reviews": len(replay.STEPS), **stats,
            "historical_ledger_additional_passes": 0, "independent_acceptance": False,
            "release_authorized": False}


def fixture_zip(path, prefix, members):
    """Package verified published members deterministically, without private ZIPs."""
    with zipfile.ZipFile(path, "x") as archive:
        for name, raw in sorted(members.items()):
            archive.writestr(zipfile.ZipInfo(prefix + "/SOURCE/" + name), raw)
    return replay.digest(path)


def project_files(stage, programs, documents, bindings):
    for name in programs:
        path = stage / name
        path.write_bytes(rebind(path.read_bytes(), bindings))
    for name in documents:
        path = stage / name
        original = path.read_bytes()
        projected = metadata(original, bindings)
        require(projected != original, "missing archive reference: " + name)
        bindings[replay.sha(original)] = replay.sha(projected)
        path.write_bytes(projected)


def native_replay(stage):
    # DEV58 saved both versions. These controls concern the original D4 run.
    with zipfile.ZipFile(replay.DATA / "DEV58_CERTIFICATES.zip") as archive:
        raw = archive.read("historical-native.json")
    require(replay.sha(raw) == replay.successor.ORIGINAL_NATIVE_SHA, "wrong historical D4 replay")
    path = stage / replay.successor.NATIVE
    with path.open("xb") as target:
        target.write(raw)


def prepare_index(stage, module, baseline):
    native_replay(stage)
    directory = "evidence/b017_build3i3_indexed_q2/"
    members = {name: successors.checked(stage, name, digest) for name, digest in baseline.items()
               if name.startswith(directory)}
    require(len(members) == 4, "incomplete index")
    path = stage / "evidence/index.zip"
    digest = fixture_zip(path, "FFBBP_B017_BUILD3I3_EXPLICIT_INDEX_2026-10-24", members)
    bindings = {replay.successor.INDEX_SHA: digest}
    if module == N22:
        replace_once(stage / module, "with pytest.raises(ValueError):validate_claim(copied)", """
 reason = {
  'classification': 'N22 false source claim or certificate status',
  'first_live_W_mean_certified_under_frozen_model_and_issued_nodes': 'N22 false source-conditional W scope',
 }.get(false_name, 'N22 false unsupported claim: ' + false_name)
 with pytest.raises(ValueError,match='^' + reason + '$'):validate_claim(copied)""")
    for label, producer, checker, _, cert, _ in replay.successor.STEPS[:2]:
        project_files(stage, ("ffbbp/" + producer + ".py", "tools/" + checker + ".py"), [cert], bindings)
        if module == "tests/test_" + producer + ".py":
            return {label + "_INDEXED_ARCHIVE": str(path)}
    raise ValueError(module)


def replace_once(path, old, new):
    raw = path.read_text()
    require(raw.count(old) == 1, "unexpected test definition in " + path.name)
    path.write_text(raw.replace(old, new))


def prepare_composition(stage):
    native_replay(stage)
    producer = "ffbbp/b017_n24_count_composition.py"
    source = ast.parse((stage / producer).read_bytes())
    inputs = {node.targets[0].id: ast.literal_eval(node.value) for node in source.body
              if isinstance(node, ast.Assign) and node.targets[0].id in ("ARCHIVES", "PINNED")}
    directories = {"N19": "b017_n19", "N21": "b017_n21", "N23": "b017_n23",
                   "BQ": "d24bq_sixteenth_history", "P14": "d24bt_phase14"}
    folder = stage / "evidence/inputs"
    folder.mkdir()
    used, bindings = set(), {}
    for key, (name, original) in inputs["ARCHIVES"].items():
        members = {}
        for file, digest in inputs["PINNED"].items():
            rel = f"evidence/{directories[key]}/{file}"
            if (stage / rel).is_file():
                members[rel] = successors.checked(stage, rel, digest)
                used.add(file)
        require(members, "missing inputs for " + key)
        prefix = Path(name).stem
        if key == "N19":
            prefix = prefix.replace("_ADD_ONLY", "")
        bindings[original] = fixture_zip(folder / name, prefix, members)
    require(len(used) == 8 and used == inputs["PINNED"].keys(), "missing N24 constituent")
    project_files(stage, (producer, "tools/verify_b017_n24_independent.py"),
                  ("evidence/b017_n24/N24_COUNT_ONLY_COMPOSITION_CERTIFICATE.json",
                   "evidence/b017_n24/N24_INDEPENDENT_COUNT_COMPOSITION_REVIEW.json"), bindings)
    # Earlier archives must be genuine regular files to reach the bad N19 digest.
    replace_once(stage / N24, "else:os.symlink(inp/name,dest)", "else:shutil.copyfile(inp/name,dest)")
    replace_once(stage / N24, "with pytest.raises((Refusal,OSError,ValueError)):",
                 "with pytest.raises(Refusal,match='N24 wrong immutable archive: .*N19'):")
    replace_once(stage / N24, "x=deepcopy(certificate);x[field]=value", """x=deepcopy(certificate);x[field]=value
 reason = 'not the scoped N24 certificate' if field == 'status' else 'forged N24 scope promotion'""")
    replace_once(stage / N24, "elif mutation=='drop_case':x['cases'].pop(CASES[1])",
                 """elif mutation=='drop_case':x['cases'].pop(CASES[1])
 reason = ('case mismatch' if mutation == 'drop_case'
           else 'N24 certificate value or normalization premise tampered')""")
    test = stage / N24
    old = "with pytest.raises(IndependentRefusal):review(inp,p)"
    require(test.read_text().count(old) == 2, "N24 mutation census")
    test.write_text(test.read_text().replace(
        old, "with pytest.raises(IndependentRefusal,match='^' + reason + '$'):review(inp,p)"))
    return {"FFBBP_N24_INPUT_DIR": str(folder)}


def prepare_reporting(stage, module, baseline, active):
    if module in (successors.R1, successors.R5):
        templates = successors.historical_templates()
        original = successors.derive(templates, baseline)[module]
        expected = successors.derive(templates, active)[module]
        for old, new in zip(original, expected, strict=True):
            require(old != new, "unchanged model pin")
            replace_once(stage / module, repr(old), repr(new))

    # Maintenance now checks normalization first. Keep each original attack
    # and add a normalized mutation so the intended deeper check still runs.
    if module == successors.R1:
        for attack, mutation in (
            ("tampered=orig.copy();k=next(iter(tampered));tampered[k]*=.5",
             "tampered[a] /= 2\n    tampered[b] += tampered[a]"),
            ("tampered=orig.copy();tampered.pop(next(iter(tampered)))",
             "tampered[b] += tampered.pop(a)"),
        ):
            replace_once(stage / module, attack, attack + """
    with pytest.raises(ValueError,match='^unnormalized joint$'):
        oracle.review(case,rep,tampered)
    tampered = orig.copy()
    a, b = sorted(orig, key=orig.get, reverse=True)[:2]
    """ + mutation)
        replace_once(stage / module, "match='discrepancy'):oracle.review(case,rep,tampered)",
                     "match='^independent full-joint discrepancy exceeded'):oracle.review(case,rep,tampered)")
        replace_once(stage / module, "match='support'):oracle.review(case,rep,tampered)",
                     "match='^full discrete joint support mismatch$'):oracle.review(case,rep,tampered)")
    elif module == R4:
        attack = "bad=dict(joint);first=next(iter(bad));bad[first]+=1e-4"
        replace_once(stage / module, attack, attack + """
    with pytest.raises(ValueError, match='^unnormalized joint$'):
        audit.review(case,result,bad)
    bad = dict(joint)
    a, b = sorted(joint, key=joint.get, reverse=True)[:2]
    bad[a] /= 2
    bad[b] += bad[a]""")


def prepare_d18(stage):
    # DEV60 already recorded both exact digests. Only order four changes by
    # one binary64 step, also reflected in the merged diagnostic.
    report = HERE.parent / "dev60/baseline/d18-haswell.json"
    expected = json.loads(report.read_bytes())["generated_sha256"]
    for file in ("D18_INDEPENDENT_GAUSS_JACOBI.json", "D18_FINAL_MATHEMATICAL_CERTIFICATE.json"):
        path = stage / "evidence/e7_e3g_d18_research" / file
        replace_once(path, "1.1238521208824456e-06", "1.1238521208824458e-06")
        require(replay.digest(path) == expected[file], "D18 Haswell diagnostic drift")


def prepare_r83(stage):
    # Only the provenance comparison uses the companion projection. Keep the
    # exact original inputs for the high-precision integrals and tilted moments.
    cert_profiles.checked_components("Haswell")
    companion = "research_cases/R83_HASWELL.json"
    (stage / companion).write_bytes(cert_profiles.PINS.read_bytes())
    replace_once(stage / R83, "data=CASES[index]", """data=CASES[index]
    pins = json.loads((ROOT / 'research_cases/R83_HASWELL.json').read_bytes())
    pin = pins[data['selected_component_sha256']]
    data = dict(data, selected_component_sha256=pin['sha256'],
                params=dict(data['params'], mu=pin['mu'], variance=pin['variance']))""")


def prepare(stage: Path, module: str):
    require(module in MODULES, "unexpected certificate module")
    baseline, active = inventories(stage)
    if module in replay.history.MODULES:
        for path, raw in expected_chain(baseline, active).items():
            if "/" in path:
                (stage / path).write_bytes(raw)
    elif module in GROUP_CHECKS:
        checker, documents = GROUP_CHECKS[module]
        producer = "ffbbp/" + module.removeprefix("tests/test_")
        bindings = {baseline[p]: active[p] for p in GROUP_SOURCES}
        project_files(stage, (producer, checker), documents, bindings)
    elif module in (N21, N22):
        return prepare_index(stage, module, baseline)
    elif module == N24:
        return prepare_composition(stage)
    elif module in (successors.R1, R4, successors.R5):
        prepare_reporting(stage, module, baseline, active)
    elif module == D18:
        prepare_d18(stage)
    elif module == R83:
        prepare_r83(stage)
    else:
        raise ValueError(module)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", required=True)
    parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        print(json.dumps(verify(Path(work)), sort_keys=True))
