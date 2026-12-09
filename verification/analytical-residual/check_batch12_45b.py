"""Check actual candidate reports; conventional foundations are review-only."""
import hashlib
import json
import re
from pathlib import Path

source = Path("verification/analytical-residual/Batch12_45B.lean")
expected = [
    "FFBBPAnalyticalResidualB.projectionFromLarger",
    "FFBBPAnalyticalResidualB.shorterPrefixMarginal",
    "FFBBPAnalyticalResidualB.prefixFiberRefinement",
    "FFBBPAnalyticalResidualB.commonRandomizedRisk",
    "FFBBPAnalyticalResidualB.fairGuessAttains",
    "FFBBPAnalyticalResidualB.constantBinaryGuessWorst",
    "FFBBPAnalyticalResidualB.coinNormalization",
    "FFBBPAnalyticalResidualB.coinMassEqualityIff",
    "FFBBPAnalyticalResidualB.coinTVExact",
    "FFBBPAnalyticalResidualB.signedProbabilityValid",
    "FFBBPAnalyticalResidualB.signedInteriorIdentifiable",
    "FFBBPAnalyticalResidualB.duplicatedBoundaryCollision",
    "FFBBPAnalyticalResidualB.duplicatedBoundaryNotIdentifiable",
    "FFBBPAnalyticalResidualB.neutralLabelIdentifiable",
    "FFBBPAnalyticalResidualB.neutralLabelAtHalf",
    "FFBBPAnalyticalResidualB.neutralLabelAbove",
    "FFBBPAnalyticalResidualB.neutralLabelBelow",
    "FFBBPAnalyticalResidualB.arbitrarilySmallBias",
    "FFBBPAnalyticalResidualB.neutralBoundaryUnstableAbove",
    "FFBBPAnalyticalResidualB.neutralBoundaryUnstableBelow"
]
text = source.read_text()
printed = re.findall(r"^#print axioms (\S+)\s*$", text, re.M)
if printed != expected:
    raise SystemExit("Candidate print list differs from the frozen review inventory")
log = Path("batch12-45b-lean.log").read_text()
pattern = re.compile(
    r"^'([^']+)' (?:does not depend on any axioms|depends on axioms:\s*\[([^\]]*)\])",
    re.M,
)
matches = list(pattern.finditer(log))
if pattern.sub("", log).strip():
    raise SystemExit("Unexpected native output; inspect the retained log")
if [m.group(1) for m in matches] != expected:
    raise SystemExit("Native declaration list differs from the frozen review inventory")
allowed = {"Classical.choice", "Quot.sound", "propext"}
rows = []
for m in matches:
    axioms = sorted(a.strip() for a in (m.group(2) or "").split(",") if a.strip())
    if set(axioms) - allowed:
        raise SystemExit(f"Additional axioms for {m.group(1)}: {axioms}")
    rows.append({"declaration": m.group(1), "axioms": axioms, "status": "REVIEW_ONLY"})
receipt = {
    "scope": "standalone analytical review only",
    "source": str(source),
    "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
    "reports": rows,
    "count": len(rows),
}
Path("batch12-45b-observed-reports.json").write_text(json.dumps(receipt, indent=2) + "\n")
print(f"Verified {len(rows)} exact declaration names and allowed analytical dependencies; no promotion.")
