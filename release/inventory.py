"""Public inputs to the DEV62 candidate. No installed FFBBP import is needed."""
from hashlib import sha256
from pathlib import Path
import json
import re
from urllib.parse import unquote
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
EDITION = "DEV62-rc.1"
BASE = "b0f2ea6ef1a1fb8aa620b7c1acfbac518e42a433"
FLAGS = dict(release_authorized=False, redistribution_approved=False, independent_acceptance=False)
BINARY_RECEIPT = "evidence/BINARY_DEPENDENCY_SCAN_RECEIPTS/installed-files.json"
PINS = {
    BINARY_RECEIPT: "6d9eef7f7a6cd0a8eb648c16c1cf1cf3b337c250b1d12e67181de81a33d524bd",
    "RELEASE_ID.json": "f98b2eb1a68849024077cd25cbec5c4a08b39641fec2611a651abfa757e30067",
    "RELEASE_SBOM.json": "4aadd0dc6d6ad201721bc911f846c0794cb42d44cb0b5bf7474a78fb03797512",
    "evidence/cold-wheels.json": "365ff76e6af26094381e23456da4c8ae36443453acf197341adfef200017ac2b",
    "evidence/notices.json": "5044071df015dbb73d509ca73d66eefd9ce17901c142b3716f72d9675ce74591",
    "evidence/runtime-only-hashed.txt": "7ae7037f5773e3ee58b0318a766b4dc3b751fe508459d4114ab385a882babd9b",
    "evidence/schema-validation.json": "4bbe0d82ecbc21160eae193f337a7f62fee2f8ac7abcdc109609f74ef8a60a74",
    "evidence/upstream.json": "ed08409fd0d089651ff4c1748182de96343da18db4a0d11b3583f8520a9501e6",
}
WORKER_LOCKS = ("runtime/requirements-native-dev54.txt",
                "verification/dev61/native/requirements-torch.txt",
                "verification/dev61/native/requirements-pypi.txt")
REFERENCE_LOCKS = ("U08_NATIVE_SOURCE_LOCKS", "U08_TRACKEVAL_SOURCE_LOCK", "U08B_NATIVE_GRAPH_LOCK",
                   "U08C_BYTETRACK_NATIVE_LOCK", "R02_DETECTOR_LOCK", "R03_CONTROLLED_SCENES")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def canonical(record):
    return (json.dumps(record, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def unique(items):
    values = dict(items)
    require(len(items) == len(values), "Duplicate JSON field")
    return values


def parse(data):
    return json.loads(data, object_pairs_hook=unique)


def read(base, path):
    ptr = base
    for part in Path(path).parts:
        require(part not in ("", ".", "..") and "/" not in part and "\\" not in part, "Invalid path")
        ptr = ptr / part
        require(not ptr.is_symlink(), f"Unexpected link at {path}")
    require(ptr.is_file(), f"Expected a regular file at {path}")
    return ptr.read_bytes()


def get(name):
    return parse(read(ROOT, name))


def locked_versions(paths, hashed=False):
    versions = {}
    for path in paths:
        for line in read(ROOT, path).decode().splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            spec, sep, pin = line.partition(" --hash=sha256:")
            require(bool(sep) == hashed and (not hashed or re.fullmatch("[a-f0-9]{64}", pin)),
                    f"Bad hash pin in {path}")
            if " @ " in spec:
                name, url = spec.split(" @ ")
                filename = unquote(Path(urlparse(url).path).name)
                require(name == "torch" and filename.startswith("torch-"), "Unexpected direct reference")
                version = filename.split("-")[1]
            else:
                name, version = spec.split("==")
            key = re.sub("[-_.]+", "-", name.lower())
            record = {"version": version, "sha256": pin} if hashed else version
            require(key not in versions or (not hashed and versions[key] == version),
                    f"Conflicting package {key} in {path}")
            versions[key] = record
    return versions


def compare_sbom(sbom, versions, runtime):
    require(sbom["bomFormat"] == "CycloneDX" and sbom["specVersion"] == "1.5", "Wrong SBOM format")
    root = sbom["metadata"]["component"]
    require((root["name"], root["version"]) == (runtime["name"], runtime["version"])
            and root["hashes"] == [{"alg": "SHA-256", "content": runtime["wheel_sha256"]}],
            "Wrong SBOM subject")
    components = sbom["components"]
    require(len(components) == len(versions) == 42 and
            {c["name"]: c["version"] for c in components} == versions, "SBOM lock mismatch")
    refs = {c["bom-ref"] for c in [root] + components}
    rows = sbom["dependencies"]
    require(len(refs) == len(rows) == 43 and {r["ref"] for r in rows} == refs
            and all(set(r["dependsOn"]) <= refs for r in rows), "Broken dependency graph")


def inventories():
    for path, pin in PINS.items():
        require(digest(read(ROOT / "release", path)) == pin, f"Changed evidence in {path}")
    identity = get("release/RELEASE_ID.json")
    runtime = identity["runtime"]
    lock = get("verification/dev61/source.json")
    require(runtime["merged_revision"] == BASE and runtime["version"] == lock["version"]
            and runtime["source_sha256"] == lock["source_sha256"], "Runtime version or source mismatch")
    for path, pin in lock["dependency_locks"].items():
        require(digest(read(ROOT / "runtime", path)) == pin, f"Dependency drift in {path}")
    for path, pin in lock["preparation"].items():
        require(digest(read(ROOT, path)) == pin, f"Build input drift in {path}")
    verification = locked_versions(["runtime/requirements-" + k + ".txt" for k in ("replay", "build", "extended")])
    build = locked_versions(["runtime/requirements-build.txt"])
    cold = get("release/evidence/cold-wheels.json")
    upstream = get("release/evidence/upstream.json")
    notices = get("release/evidence/notices.json")
    compare_sbom(get("release/RELEASE_SBOM.json"), verification, runtime)
    schema = get("release/evidence/schema-validation.json")
    require(schema["validated"] is True and schema["sbom_sha256"] == PINS["RELEASE_SBOM.json"],
            "Missing baseline schema receipt")
    require(verification.keys() == upstream.keys() == notices.keys() and len(cold) == 28
            and cold.keys() < verification.keys() and not cold.keys() & build.keys(),
            "Profile sets disagree")
    require(locked_versions(["release/evidence/runtime-only-hashed.txt"], True) ==
            {k: {"version": v["version"], "sha256": v["sha256"]} for k, v in cold.items()}, "Cold lock differs")
    binary = get("release/" + BINARY_RECEIPT)
    require(binary["security_review_complete"] is False and all(binary[k] is False for k in FLAGS)
            and len(binary["files"]) == 11 and binary["files"].keys() <= verification.keys()
            and sum(map(len, binary["files"].values())) == 184, "Binary inventory differs")
    rows = {}
    notice_table = []
    for name, version in sorted(verification.items()):
        info, wheel = notices[name], upstream[name]
        found = info["notice_candidates_sha256"]
        require(version == info["version"] == wheel["version"] and wheel["cold_install"] == (name in cold)
                and len(binary["files"].get(name, {})) == wheel["binary_files_matched"]
                and len(found) == wheel["notice_files_matched"] and info["redistribution_approved"] is False,
                f"Version, notice count or permission differs for {name}")
        require(all(any(p.endswith("/" + label) for p in found) for label in info["declared_license_files"]),
                f"Unmatched license filename for {name}")
        if name in cold:
            require(all(wheel[k] == v for k, v in cold[name].items()), f"Cold wheel mismatch for {name}")
        rows[name] = {**wheel, "declared_expression": info["license_expression"],
                      "role": "runtime" if name in cold else "build" if name in build else "verification",
                      "rights_review": "OPEN", "redistribution_approved": False}
        expression = info["license_expression"] or "Unspecified"
        notice_table.append(f"| {name} | {version} | {rows[name]['role']} | {expression} | {len(found)} |")
    notices_text = read(ROOT, "THIRD_PARTY_NOTICES.md").decode().splitlines()
    require([line for line in notices_text if line.startswith("| ")][1:] == notice_table,
            "Third-party summary differs from package notices")
    require(sum(len(n["notice_candidates_sha256"]) for n in notices.values()) == 114, "Wrong notice count")
    for path, pin in zip(WORKER_LOCKS[1:], (
        "6eb5d378712a0df0406bc81f50390e71491e6676c0c20097de0a5b6b8e2c8440",
        "11cfdcde41c13b13aee0bcf14e0491516d690f1f8a62710ac5ea68e3549b812b",
    ), strict=True):
        require(digest(read(ROOT, path)) == pin, f"Native lock changed in {path}")
    cpu = locked_versions(WORKER_LOCKS[:1], True)
    private = locked_versions(WORKER_LOCKS[1:], True)
    require(len(cpu) == 40 and len(private) == 43, "Unexpected worker profiles")
    refs = {name: digest(read(ROOT, f"runtime/source/release/{name}.json")) for name in REFERENCE_LOCKS}
    detector = get("runtime/source/release/R02_DETECTOR_LOCK.json")
    return {
        "edition": EDITION, "runtime": runtime, "packages": rows,
        "workers": {
            "optional_cpu": {"python": "3.12.16", "included": False, "pins": cpu},
            "native_research": {"python": "3.13.5", "included": False, "pins": private},
            "source_lock_sha256": refs, "detector_reference": {
                k: detector[k] for k in ("profile", "vendor_version", "vendor_commit", "checkpoint_sha256")
            },
        }, **FLAGS
    }
