"""Validate the per-declaration reports for this review-only experiment."""

import re
from pathlib import Path

allowed = {"propext", "Classical.choice", "Quot.sound"}
pattern = re.compile(r"^'([^']+)' (?:does not depend on any axioms|depends on axioms:\s*\[([^\]]*)\])", re.M)

for source in sorted(Path("verification/analytical").glob("*.lean")):
    expected = re.findall(r"^#print axioms (\S+)\s*$", source.read_text(), re.M)
    log = (Path("analytical-logs") / (source.stem + ".log")).read_text()
    records = list(pattern.finditer(log))
    if not expected or len(expected) != len(records):
        raise ValueError(f"{source}: expected {len(expected)} reports, received {len(records)}")
    for name, match in zip(expected, records):
        qualified = match.group(1)
        if qualified != name and not qualified.endswith("." + name):
            raise ValueError(f"Unexpected declaration: {qualified} for {name}")
        dependencies = {a.strip() for a in (match.group(2) or "").split(",") if a.strip()}
        if dependencies - allowed:
            raise ValueError(f"Additional axioms for {qualified}: {dependencies - allowed}")
    print(f"{source.name}: verified {len(records)} dependency reports")
