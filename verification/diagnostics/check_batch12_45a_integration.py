"""Exact strict-root replay against the frozen, observed native delta."""
import hashlib
import json
from pathlib import Path
from BATCH12_36_CHECK_ENVIRONMENT import check_proof_sources, read_environment, source_entries

ROOT = Path(".")
prefix = "FFBBP.ResidualFiniteReview."
marker = b"\n/- Batch 12.45A strict-root integration: exact historical candidate declarations follow. -/\n"
expected_root_blob = "24fe5ef86c197aadb72079634590c70016c8b439"
expected_declarations = [
    {
        "name": "FFBBP.ResidualFiniteReview.hiddenMix",
        "kind": "definition"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.reducedInitial",
        "kind": "definition"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.reducedNext",
        "kind": "definition"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.hiddenInitialAgreement",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.hiddenNextZero",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.hiddenNextOne",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.hiddenNextDistinguishable",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.hiddenFixedWitness",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.parameterPoint",
        "kind": "definition"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.assumedCoin",
        "kind": "definition"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.hypotheticalCoin",
        "kind": "definition"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.pointMean",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.pointVariance",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.assumedEventMatchesMean",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.hypotheticalEventProbability",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.pointParameterError",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.keepFace",
        "kind": "definition"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.faceTwo",
        "kind": "definition"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.otherKeptFaces",
        "kind": "definition"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.dieKeptPositive",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.conditionedDie",
        "kind": "definition"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.dieKeptProbability",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.dieAlternatives",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.dieExcludedAndExhaustive",
        "kind": "theorem"
    },
    {
        "name": "FFBBP.ResidualFiniteReview.dieFaceTwoNotCertain",
        "kind": "theorem"
    }
]

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def inventory(path):
    rows, modules = read_environment(Path(path).read_text())
    return set(modules), {r["name"]: r for r in rows}

check_proof_sources(ROOT)
old_root, sep, body = (ROOT / "FFBBP.lean").read_bytes().partition(marker)
if sep != marker or git_blob(old_root) != expected_root_blob:
    raise SystemExit("Previous root bytes changed")
candidate = (ROOT / "verification/candidates/Batch12_45A.lean").read_bytes()
start = candidate.index(b"namespace FFBBP.ResidualFiniteReview\n")
if body != candidate[start:]:
    raise SystemExit("Integrated declaration bytes differ from the verified candidate")
actual_source = source_entries("FFBBP.lean", body.decode())
expected_source = [("FFBBP", d["name"], d["kind"], False) for d in expected_declarations]
if actual_source != expected_source:
    raise SystemExit("Unexpected explicit declaration delta")

old_modules, old = set(), {}
for p in ("verification/evidence/BATCH12_36_ENVIRONMENT_AUDIT.log",
          "verification/evidence/FINITE_EVIDENCE_ENVIRONMENT.log"):
    mods, rows = inventory(p)
    if old_modules & mods or old.keys() & rows.keys():
        raise SystemExit("Overlapping historical inventories")
    old_modules.update(mods)
    old.update(rows)
new_modules, new = inventory("environment-audit.log")
if len(old) != 2407 or len(old_modules) != 51 or new_modules != old_modules:
    raise SystemExit("Historical baseline or module set changed")
if any(new.get(name) != row for name, row in old.items()):
    raise SystemExit("Historical native constant removed or changed")
delta = [new[n] for n in sorted(new.keys() - old.keys())]
declared = {d["name"]: d["kind"] for d in expected_declarations}
for row in delta:
    user = row["user_name"]
    if (row["module"] != "FFBBP" or not user.startswith(prefix)
            or row["unsafe"] or row["axioms"]
            or row["kind"] not in {"definition", "theorem"}
            or not any(user == n or user.startswith(n + ".") for n in declared)):
        raise SystemExit(f"Unexpected or non-strict native addition: {row}")
for name, kind in declared.items():
    row = new.get(name)
    if name in old or not row or row["kind"] != kind or row["private"]:
        raise SystemExit(f"Missing explicit declaration: {name}")
if not delta:
    raise SystemExit("Missing native delta")
frozen = json.loads((ROOT / "verification/evidence/BATCH12_45A_FROZEN_NATIVE_DELTA.json").read_text())
digest = hashlib.sha256(json.dumps(frozen["native_delta"], sort_keys=True,
    separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
if digest != "67ba8fc55e7cbf4368d3bafcdc36cff628032ae74f3ccd24ea8e707a969fa47d":
    raise SystemExit("Frozen capture digest mismatch")
if (len(delta) != 28 or len(new) != 2435 or len(new_modules) != 51
        or delta != frozen["native_delta"]):
    raise SystemExit("Exact observed native delta mismatch")
receipt = {
    "old_count": len(old), "old_modules": len(old_modules),
    "new_count": len(new), "new_modules": len(new_modules),
    "explicit_new_count": len(declared), "named_new_count": 15,
    "historical_records_unchanged": True, "native_delta": delta,
    "status": "PASS_EXACT_FROZEN_DELTA_REPLAY",
}
Path("batch12-45a-native-delta.json").write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")
print(f"Verified all {len(old)} historical native records and exact frozen {len(delta)}-record delta; {len(new)} total.")
