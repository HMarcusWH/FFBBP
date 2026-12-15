"""Reconstruct the expected selection from a trusted checkout and DEV61 receipts."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_STORED, ZipInfo
import argparse
import json
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from distribution import distribution
from inventory import BASE, EDITION, FLAGS, PINS, ROOT, canonical, digest, get, inventories, parse, read, require

BUNDLE = "FFBBP_DEV62_RESEARCH_CANDIDATE.zip"
MANIFEST = "RELEASE_MANIFEST_SHA256.json"
SCOPE = ("CAPABILITY_MATRIX.json", "LICENSE_AND_REDISTRIBUTION_MATRIX.json")
PUBLIC = ("CITATION.cff", "CHANGELOG.md", "THIRD_PARTY_NOTICES.md", "governance/PUBLICATION_SCOPE.md",
          "verification/dev61/source.json", "verification/dev62/results/DEV61_CENSUS.json",
          "verification/dev62/results/DEV62_REPETITION.json", "verification/dev62/results/metrics.json",
          "verification/dev62/results/trials.csv", "verification/dev62/claims.json",
          "verification/dev62/requirements.json",
          "verification/dev62/summary.json", "release/RELEASE_NOTES.md")
IDS = {f"B{i:03}" for i in range(1, 69)} | {f"F{i:03}" for i in range(1, 7)}


def guard_decisions(rights, capabilities):
    for record in (rights, capabilities):
        require(record["edition"] == EDITION and record["release_authorized"] is False
                and record["independent_acceptance"] is False, "Unreviewed change of status")
    require(rights["project_license"] is None and rights["redistribution_approved"] is False
            and capabilities["operational_authority"] is False, "Unreviewed authority")
    categories = rights["categories"]
    require(set(categories) == {"code", "paper", "mathematics", "synthetic_data", "raw_data",
                                "third_party_dependencies", "models", "private_evidence"}
            and all(c["decision"] in {"OWNER_DECISION_REQUIRED", "RIGHTS_REVIEW_REQUIRED",
                                      "SEPARATE_REVIEW", "EXCLUDED"} for c in categories.values()),
            "Missing category or unsupported clearance")


def admission(claims, requirements, summary):
    for record in (claims, requirements, summary):
        require(record["source_revision"] == BASE and record["independent_acceptances"] == 0
                and record["release_authorized"] is False, "Unexpected register scope")
    rows = requirements["requirements"]
    require(len(rows) == summary["requirements"] == summary["open"] == 74
            and {r["id"] for r in rows} == IDS and summary["subtasks"] == 370
            and sum(len(r["subtasks"]) for r in rows) == 370
            and all(r["status"] == "OPEN_UNQUALIFIED" and r["independent_acceptance"] is False
                    for r in rows), "Requirement, subtask or status drift")
    ids = sorted(r["id"] for r in claims["claims"])
    require(len(ids) == len(set(ids)) == summary["claims"] and ids
            and all(c["limitation"] and c["sources"] and c["independent_acceptance"] is False
                    for c in claims["claims"]), "Incomplete or duplicate claims")
    return {"edition": EDITION, "documented_claim_ids": ids, "independently_accepted_claims": [],
            "open_requirements": sorted(IDS), "subtasks": 370, **FLAGS}


def reviewed_files():
    for check in ("register.py", "tools/results.py"):
        subprocess.run([sys.executable, "-I", "-B", f"verification/dev62/{check}", "--check"],
                       cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    inventory = inventories()
    guard_decisions(*(get(f"release/{name}") for name in reversed(SCOPE)))
    # Preserve the original candidate's citation and changelog after the paper revision.
    archived = {"CITATION.cff": "release/legacy/CITATION.cff",
                "CHANGELOG.md": "release/legacy/changelog.txt"}
    public = {path: read(ROOT, archived.get(path, path)) for path in PUBLIC}
    require(digest(public["CITATION.cff"]) == "dc9d6003a29c38c5fac306afa6b4acedd4724432faf3b0013b3e1ac05bcfefdd"
            and digest(public["CHANGELOG.md"]) == "06920cd35a070f56eb67e53fca1bf993739927bf19c2a2cc50e078b43193cb8b",
            "Archived candidate metadata differs")
    for path in (*PINS, *SCOPE):
        public[path] = read(ROOT / "release", path)
    for name, raw in public.items():
        data = raw.decode("utf-8")
        require(data.strip() and not any(s in data for s in ("drive.google.com/", "docs.google.com/",
                                                             "file://", "/workspace/scratch/", "/dev/shm/")),
                f"Empty file or private reference in {name}")
    public["CLAIM_ADMISSION.json"] = canonical(admission(*(
        parse(public[f"verification/dev62/{key}.json"]) for key in ("claims", "requirements", "summary"))))
    return public, inventory


def checkout():
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=ROOT, text=True).strip()
    return {"checkout_head": git("rev-parse", "HEAD"), "checkout_tree": git("rev-parse", "HEAD^{tree}"),
            "checkout_clean": not git("status", "--porcelain", "--untracked-files=normal")}


def expected_files(dist):
    subprocess.run([sys.executable, "-I", "-B", "verification/dev61/edition.py", "--check"],
                   cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    initial = checkout()
    files, inventory = reviewed_files()
    source = {"edition": EDITION, "runtime_revision": BASE, **initial,
              "register_sha256": {k: digest(v) for k, v in files.items() if k.startswith("verification/")},
              "selection": "Reviewed public records plus the exact DEV61 wheel and sdist",
              "excluded": sorted(parse(files["CAPABILITY_MATRIX.json"])["excluded"]), **FLAGS}
    files["SOURCE_AND_CLAIM_SCOPE.json"] = canonical(source)
    files.update(distribution(dist, inventory))
    require(initial == checkout(), "Checkout changed during preparation")
    files[MANIFEST] = canonical({"edition": EDITION, "files": {
        k: {"bytes": len(v), "sha256": digest(v)} for k, v in files.items()}, **FLAGS})
    return files


def entry(name):
    info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = ZIP_STORED
    info.create_system = 3
    info.external_attr = 0o100600 << 16
    return info


def verify_directory(directory, expected):
    require(directory.is_dir() and not directory.is_symlink(), "Expected an extracted directory")
    dirs = {str(p) for name in expected for p in Path(name).parents if p != Path(".")}
    actual = set()
    for path in directory.rglob("*"):
        name = path.relative_to(directory).as_posix()
        require(not path.is_symlink(), f"Linked member {name}")
        if path.is_dir():
            require(name in dirs, f"Extra directory {name}")
        else:
            require(name in expected and path.is_file() and path.stat().st_nlink == 1, f"Invalid member {name}")
            require(path.stat().st_size == len(expected[name]) and read(directory, name) == expected[name],
                    f"Unexpected bytes in {name}")
            actual.add(name)
    require(actual == expected.keys(), f"Missing members {sorted(expected.keys() - actual)}")


def canonical_zip(files):
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        for name, data in sorted(files.items()):
            archive.writestr(entry(name), data)
    return stream.getvalue()


def verify_zip(path, expected):
    require(path.is_file() and not path.is_symlink(), "Expected a regular ZIP file")
    reference = canonical_zip(expected)
    require(path.stat().st_size == len(reference), "Unexpected ZIP length")
    data = path.read_bytes()
    require(data == reference, "ZIP bytes differ from the selected inputs and canonical packaging")
    with ZipFile(BytesIO(data)) as archive, TemporaryDirectory() as work:
        root = Path(work)
        require(archive.namelist() == sorted(expected) and not archive.comment,
                "Unexpected, missing, reordered or duplicate archive entries")
        for info in archive.infolist():
            name = info.filename
            ref = entry(name)
            require(info.orig_filename == name and info.file_size == len(expected[name])
                    and info.compress_size == info.file_size and not info.flag_bits
                    and info.compress_type == ref.compress_type and info.external_attr == ref.external_attr
                    and info.date_time == ref.date_time and not info.extra and not info.comment,
                    f"Unexpected metadata for {name}")
            dest = root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(archive.read(info))
        verify_directory(root, expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Check public evidence without binary inputs")
    mode.add_argument("--bundle", type=Path, help="Verify a generated candidate ZIP")
    mode.add_argument("--extracted", type=Path, help="Verify an already extracted candidate")
    parser.add_argument("--distribution", type=Path, help="Original DEV61 cold distribution directory")
    args = parser.parse_args()
    if args.check:
        if args.distribution is not None:
            parser.error("--check uses no build directory")
        _, inventory = reviewed_files()
        print(json.dumps({"check": "public_records", "packages": len(inventory["packages"]),
                          "open_requirements": len(IDS), "edition": EDITION, **FLAGS}))
        return
    if args.distribution is None:
        parser.error("Provide the original --distribution directory")
    files = expected_files(args.distribution)
    if args.bundle:
        verify_zip(args.bundle, files)
    else:
        verify_directory(args.extracted, files)
    print(json.dumps({"check": "extracted_files", "members": len(files), "edition": EDITION, **FLAGS}))


if __name__ == "__main__":
    main()
