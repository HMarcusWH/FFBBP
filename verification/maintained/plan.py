"""One routing decision for each R8 identity. Never expand truncated labels."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import owners
from owners import HERE, ROOT, require, sweep
import study

BASELINE_SOURCE = "b68323e3afd93cc83f5f4561f616be097ad6926e1271cc63b4b22a6561743338"
SOURCE = "99b351b64028bf5eb1a263939e41f34bc701c8ec672529cdbdbee3418da2b4d7"
LEDGER = ROOT / "verification/evidence/DEV54_SWEEP_IDENTITIES.csv"
EXTENT = "test_extent.py"
NATIVE = {"tests/test_u06_gp_graph_contract.py", "tests/test_dev54_native_backends.py"}
PUBLIC = tuple(f"public-{n}" for n in range(8))
PROFILES = PUBLIC + ("host", "native")
REASONS = {
    "BYTETRACK_PROCESS_PROFILE": "Dedicated U08C process, pinned Python/Torch and four ByteTrack vendor roots",
    "BYTETRACK_ARCHIVE": "Original U08C runtime ZIP with pinned native files",
    "R02_NATIVE_INPUTS": "R02 vendor runtime, original checkpoint or indexed MOT images",
    "TRACKEVAL_ARCHIVE": "Original TrackEval archive and pinned Python environment",
    "U08_NATIVE_ROOTS": "Pinned Stone Soup or TrackEval vendor tree",
    "TORCH_PROFILE": "U08B original source-manifest graph environment, distinct from DEV54 CPU Torch",
}


def fingerprint(name):
    return sweep.sha(name.encode())


def baseline(raw):
    """Expand inclusive row ranges from the fresh primary sweep in frozen ledger order."""
    data = (HERE / "baseline.json").read_bytes()
    require(sweep.sha(data) == "ec2ea26a44ff6dec069e577504217781357a739a9a2ef4207b227495fb13a1cb",
            "baseline projection drift")
    census = json.loads((ROOT / "paper/current/census.json").read_bytes())
    require(census["source"] == BASELINE_SOURCE and census["ledger"] == sweep.sha(LEDGER.read_bytes()),
            "wrong comparison edition")
    outcomes = ["passed"] * len(raw)
    for verdict, ranges in json.loads(data).items():
        for pair in ranges.split():
            left, _, right = pair.partition("-")
            lo, hi = int(left), int(right or left)
            require(0 <= lo <= hi < len(raw), "invalid case range")
            for n in range(lo, hi + 1):
                require(outcomes[n] == "passed", "duplicate disposition")
                outcomes[n] = verdict
    require(Counter(outcomes) == census["primary_disposition"], "primary outcomes disagree")
    return outcomes


def manifest():
    require(json.loads(owners.maintenance.LOCK.read_bytes())["source_sha256"] == SOURCE,
            "unreviewed maintenance edition")
    require(sweep.sha(LEDGER.read_bytes()) == "016a17a390f8e492ac3dfc02740ab8a2124d020eb076a4823f43d14471995f18",
            "historical ledger drift")
    with LEDGER.open(newline="") as stream:
        raw = list(csv.DictReader(stream))
    archived = sweep.historical()
    selected = {r["frozen_identity_sha256"]: r["selected_outcome"] for r in archived}
    index = {r["frozen_identity_sha256"]: r["test_identity"] for r in archived}
    require(len(raw) == len(index) == len(archived) == 8028 and
            {r["frozen_identity_sha256"]: r["historical_identity"] for r in raw} == index, "R8 disagreement")
    require(sweep.sha((HERE / "external.json").read_bytes()) ==
            "38e15f52521a5deb3173ebde6363759510c790e35fcc6cc42f7bdab1c871b4cd", "exclusions changed")
    require(sweep.sha((HERE / "extra.json").read_bytes()) ==
            "720dfe67c2be478c5314eb3930d79bb7dfc33e1a63e0db344e41523556525674", "additional cases changed")
    external = json.loads((HERE / "external.json").read_bytes())
    exclusions = {key: group for group, keys in external.items() for key in keys}
    require(len(exclusions) == sum(map(len, external.values())) == 79 and exclusions.keys() <= index.keys()
            and set(external) == REASONS.keys(), "unrecognized external selection")
    result = {}
    for row, prior in zip(raw, baseline(raw), strict=True):
        key = row["frozen_identity_sha256"]
        module = row["source_module"]
        if not module:
            module = owners.LEGACY if row["historical_identity"].startswith("r92.") else owners.CUSTODY
        group = exclusions.get(key, "")
        require(not group or (prior in ("failed", "error") and row["reason_key"] == group and module not in NATIVE), "incorrect exclusion")
        result[key] = dict(module=module, label=index[key], external=group, historical=True,
                           r8=selected[key], primary=prior)
    extra = json.loads((HERE / "extra.json").read_bytes())
    for module, names in extra.items():
        for name in names:
            key = fingerprint(name)
            require(key not in result, "duplicate additional case")
            result[key] = dict(module=module, label=name, external="", historical=False, r8="", primary="")
    require(len(result) == 8028 + 35 + 38, "missing additional regression")
    modules = sorted({r["module"] for r in result.values()} - NATIVE - study.HOST)
    routes = {module: PUBLIC[n % len(PUBLIC)] for n, module in enumerate(modules)}
    routes.update(dict.fromkeys(study.HOST, "host"))
    routes.update(dict.fromkeys(NATIVE, "native"))
    for row in result.values():
        row["profile"] = routes[row["module"]]
    return result


def selection(rows, profile):
    return {key: row for key, row in rows.items() if row["profile"] == profile}


def counts(rows):
    return dict(Counter("external" if row["external"] else "maintained" if row["historical"] else "additional"
                        for row in rows.values()))


def write_maps(out, rows, results):
    out.mkdir(parents=True, exist_ok=True)
    for name in ("map", "external", "additional"):
        with (out / (name + ".csv")).open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["identity_sha256", "label", "r8_selected_outcome", "corrected_primary", "profile", "module",
                             "maintained_outcome", "prerequisite"])
            for key, row in rows.items():
                if row["historical"] != (name != "additional"):
                    continue
                if name == "external" and not row["external"]:
                    continue
                status = results[key]["status"] if key in results else "unverified"
                module = row["module"]
                if module == owners.LEGACY:
                    module = row["label"].split("::")[0].split(".")[2]
                    module = f"r92/tests/{module}.py"
                writer.writerow([key, row["label"], row["r8"], row["primary"], row["profile"], module, status,
                                 REASONS.get(row["external"], "")])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    rows = manifest()
    write_maps(parser.parse_args().out, rows, {})
    print(counts(rows))
