"""Cross-check the public index, preprint, historical sweep and DEV61 ledger offline."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parent / "verification/dev62"
# Reviewed rows for this edition, including the section titles and evidence links.
INDEX = "ecfe948cb1df62cee8acd5af529b01a8f8d639497df24cb5deb27063cac54146"
SWEEP = "518a783252feb344c28dac2176945407ac234758395e8d109deb47eab8bdc12b"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def check_index():
    rows = [s for s in (HERE / "SECTIONS.md").read_text(encoding="utf-8").splitlines()
            if re.match(r"^\| \d+ \|", s)]
    require(len(rows) == 31, "Incomplete section index")
    labels, families = set(), set()
    for i, row in enumerate(rows, 1):
        _, section, title, links, claims, _ = row.split("|")
        require(int(section) == i and title.strip() and claims.split(), f"Section {i}")
        families.update(claims.split())
        labels.update(re.findall(r"\[([MIB]\d+)\]", links))
    register = json.loads((REVIEW / "claims.json").read_bytes())["claims"]
    require(families == {r["id"] for r in register} == {f"C{i:02}" for i in range(1, 51)},
            "Unmapped claim families")
    require(labels == {f"{kind}{i}" for kind, n in (("M", 5), ("I", 6), ("B", 6))
                       for i in range(1, n + 1)}, "Missing specification references")
    require(sha256(("\n".join(rows) + "\n").encode()).hexdigest() == INDEX,
            "Check the index against the reviewed manuscript before updating the row digest")


def check_records(guide):
    raw = (HERE / "source-sweep.json").read_bytes()
    require(sha256(raw).hexdigest() == SWEEP, "PR 66 source record differs")
    record = json.loads(raw)
    fields = record["fields"]
    counts = fields["historical_counts"]
    require(sum(counts.values()) == fields["historical_identity_count"] == 8028 and
            fields["all_source_tests_passed"] is False and record["run"] in guide,
            "Source sweep accounting")
    ledger = json.loads((REVIEW / "results/DEV61_CENSUS.json").read_bytes())
    totals = Counter()
    for group in ledger["groups"]:
        totals[group["evidence"]] += group["count"]
    require(totals == {"DEV61 direct or original inputs": 7807, "DEV61 separate replay": 217,
                       "Historical owner only": 4}, "Table T12 contexts")
    require(all(f"{n:,}" in guide for n in (*counts.values(), *totals.values(), 8028)),
            "Companion census totals")


def main():
    guide = (HERE / "README.md").read_text(encoding="utf-8")
    pdf = HERE / "FFBBP_2_0_MASTER_PAPER.pdf"
    require(pdf.name in guide and sha256(pdf.read_bytes()).hexdigest() in guide,
            "Companion PDF name or digest differs")
    check_index()
    check_records(guide)
    print("Verified the PDF reference, 31 sections, 50 claim families, 17 specification "
          "references and two views of 8,028 test identities.")


if __name__ == "__main__":
    main()
