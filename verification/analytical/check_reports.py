"""Check the exact declarations and axiom sets in the analytical replay."""

import hashlib
import json
import re
from pathlib import Path

directory = Path("verification/analytical")
baseline = json.loads((directory / "PINNED_ANALYTICAL_REPORTS.json").read_text())
references = {entry["source"]: entry for entry in baseline["records"]}
sources = sorted(directory.glob("*.lean"))
if set(references) != {source.name for source in sources}:
    raise ValueError("The replay source files differ from the analytical evidence inventory")

allowed = {"propext", "Classical.choice", "Quot.sound"}
pattern = re.compile(
    r"^'([^']+)' (?:does not depend on any axioms|depends on axioms:\s*\[([^\]]*)\])", re.M
)
for source in sources:
    reference = references[source.name]
    if hashlib.sha256(source.read_bytes()).hexdigest() != reference["source_sha256"]:
        raise ValueError(f"{source}: source digest differs from the checked input")
    expected = re.findall(r"^#print axioms (\S+)\s*$", source.read_text(), re.M)
    log = (Path("analytical-logs") / (source.stem + ".log")).read_text()
    records = list(pattern.finditer(log))
    if not expected or len(expected) != len(records):
        raise ValueError(f"{source}: expected {len(expected)} reports, received {len(records)}")
    observed = []
    for name, match in zip(expected, records):
        qualified = match.group(1)
        if qualified != name and not qualified.endswith("." + name):
            raise ValueError(f"Unexpected declaration: {qualified} for {name}")
        axioms = sorted(a.strip() for a in (match.group(2) or "").split(",") if a.strip())
        if set(axioms) - allowed:
            raise ValueError(f"{qualified}: additional axiom dependencies {axioms}")
        observed.append({"declaration": qualified, "axioms": axioms})
    if observed != reference["reports"]:
        raise ValueError(f"{source}: native declaration or axiom output differs from the record")
    print(f"{source.name}: verified {len(records)} dependency reports")
