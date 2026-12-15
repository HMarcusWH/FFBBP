"""Reconcile a DEV61 cold-build directory against the reviewed byte identities.

The source of the expected hashes is the reviewed checkout. A matching build
alone confers no distribution rights or independent acceptance.
"""
from io import BytesIO
from pathlib import PurePosixPath
import re
import tarfile
from zipfile import ZipFile

from inventory import BINARY_RECEIPT, FLAGS, ROOT, canonical, compare_sbom, digest, get, parse, read, require


RECORDS = {
    "archive-review.json", "build-0.log", "build-1.log", "build-check.json", "build-from-sdist.log",
    "checkout.log", "cold.json", "dependency-files.json", "installed.json", "notices.json",
    "profiles.json", "runtime-only-hashed.txt", "runtime-only.txt", "sbom.cdx.json",
    "schema-validation.json", "selected.txt", "source-files.json", "wheel-files.json", "witnesses.json",
} | {f"{profile}-test_{name}.log" for profile in ("cold", "installed") for name in ("bounds", "posterior", "tails")}


def names(runtime):
    stem = "ffbbp_runtime-" + runtime["version"]
    return stem + "-py3-none-any.whl", stem + ".tar.gz"


def zip_hashes(raw):
    with ZipFile(BytesIO(raw)) as archive:
        members = {}
        for entry in archive.infolist():
            name = entry.filename
            p = PurePosixPath(name)
            require(name not in members and p.as_posix() == name and not p.is_absolute()
                    and ".." not in p.parts and "\\" not in name, "Unexpected ZIP member")
            members[name] = digest(archive.read(entry))
    return members


def check_archives(wheel, source, report, wheel_map):
    # Only open archives whose exact outer digests have already been checked.
    observed = zip_hashes(wheel)
    require(observed == wheel_map and len(observed) == 419, "Wheel inventory mismatch")
    nested = report["embedded_research_archive_members"]
    require(len(nested) == 1 and len(next(iter(nested.values()))) == 47, "Unexpected research archive")
    prefix = names(get("release/RELEASE_ID.json")["runtime"])[1].removesuffix(".tar.gz") + "/"
    files = {}
    with tarfile.open(fileobj=BytesIO(source), mode="r:gz") as archive:
        for info in archive:
            if info.isdir():
                continue
            name = info.name.removeprefix(prefix)
            require(info.isfile() and info.name.startswith(prefix) and name not in files
                    and name in report["sdist_members_sha256"], "Unexpected source member")
            raw = archive.extractfile(info).read()
            files[name] = digest(raw)
            if name in nested:
                require(zip_hashes(raw) == nested[name] and
                        observed["ffbbp/_assets/" + name] == files[name], "Embedded archive mismatch")
    require(files == report["sdist_members_sha256"] and len(files) == 425, "Source archive mismatch")
    require(report["rights_review_complete"] is False and report["redistribution_approved"] is False,
            "Unexpected archive rights decision")
    return {"wheel_members": len(observed), "wheel_payload_members": report["wheel_payload_members"],
            "sdist_files": len(files), "nested_members": sum(map(len, nested.values())),
            "wheel_members_sha256": observed, "sdist_members_sha256": files,
            "embedded_research_archive_members": nested, "backend_metadata": report["backend_metadata"],
            "archive_scope": "Exact DEV61 distribution and embedded B16 file digests",
            "archive_review_sha256": digest(canonical(report)), "rights_review_complete": False, **FLAGS}


def check_install(records, runtime):
    cold = parse(records["cold.json"])
    installed = parse(records["installed.json"])
    witnesses = parse(records["witnesses.json"])
    require(witnesses["imports"] == sorted(get("verification/dev61/source.json")["additions"])
            and witnesses["hgco_replayed"] is True and witnesses["moment"]["certificate_valid"] is True
            and witnesses["joint"]["joint_path_law_certified"] is True, "Missing installed probes")
    require(installed["python"] == "3.12.16" and installed["journal_states"] == 6 and
            {k: v["version"] for k, v in installed["runtime_dependencies"].items()} ==
            {k: v["version"] for k, v in cold["acquired"].items()}, "Installed profile changed")
    for record in (cold, installed):
        require(record["version"] == runtime["version"] and record["wheel_sha256"] == runtime["wheel_sha256"]
                and record["adapter_contracts"] == 5 and record["R92_profiles"] == 6
                and all(record[k] is True for k in ("checkpoint_parity", "hypotheses_checked",
                    "B16_members_checked", "C2_frozen_anchors_checked", "R93_policy_checked",
                    "synthetic_dynamic_smoke", "lazy_numerical_imports"))
                and record["full_release_authorized"] is False,
                "Installation identity or decision mismatch")
    require(cold["install"] == "OFFLINE_AFTER_ONLINE_ACQUISITION"
            and cold["acquired"] == get("release/evidence/cold-wheels.json")
            and cold["dependency_lock_sha256"] == digest(records["runtime-only-hashed.txt"])
            and records["runtime-only-hashed.txt"] == read(ROOT, "release/evidence/runtime-only-hashed.txt"),
            "Unexpected cold-install dependencies")
    tests = {}
    for profile in ("installed", "cold"):
        for name, count in (("bounds", 8), ("posterior", 8), ("tails", 12)):
            log = f"{profile}-test_{name}.log"
            text = records[log].decode()
            require(re.search(rf"Ran {count} tests in [0-9.]+s\s+OK\s*\Z", text)
                    and len(re.findall(r"^test_.* \.\.\. ok$", text, flags=re.MULTILINE)) == count,
                    f"Incomplete tests in {log}")
            tests[log] = {"passed": count, "sha256": digest(records[log])}
    return {"tests": tests, "probe_sha256": digest(records["witnesses.json"]),
            "installed_sha256": digest(records["installed.json"]), "cold_sha256": digest(records["cold.json"]),
            "cold_install": cold["install"], "runtime_wheel_count": len(cold["acquired"]),
            "version": installed["version"], "python": installed["python"],
            "checkpoint_parity": True, "journal_states": installed["journal_states"],
            "adapter_contracts": installed["adapter_contracts"], **FLAGS}


def check_dependency_files(record, sbom):
    require(record.keys() == {c["name"] for c in sbom["components"]}, "Different installed dependencies")
    for component in sbom["components"]:
        files = record[component["name"]]
        props = {p["name"]: p["value"] for p in component["properties"]}
        require(props["ffbbp:installed-file-count"] == str(len(files))
                and props["ffbbp:installed-file-manifest-sha256"] == digest(canonical(files)),
                f"SBOM file inventory differs for {component['name']}")
    pattern = re.compile(r"\.(?:so(?:\.\d+)*|dll|pyd|dylib|a|o|lib|exe|whl)$", re.I)
    observed = {}
    for package, files in record.items():
        binaries = {name: pin for name, pin in files.items() if pattern.search(name)}
        if binaries:
            observed[package] = binaries
    expected = get("release/" + BINARY_RECEIPT)["files"]
    require(observed == expected, "Installed binaries differ from reviewed profile")
    for name, package in get("release/evidence/notices.json").items():
        require(package["notice_candidates_sha256"].items() <= record[name].items(),
                f"Installed notice differs in {name}")


def distribution(directory, inventory):
    meta = get("release/RELEASE_ID.json")
    runtime, evidence = meta["runtime"], meta["evidence"]
    raw = read(directory, "candidate.json")
    result = parse(raw)
    require(result["schema"] == "FFBBP_DEV61_PACKAGE_V1" and result["source"] == get("verification/dev61/source.json"),
            "Unexpected source edition")
    require(all(result[k] is False for k in FLAGS)
            and all(result[k] is True for k in ("repository_build_identical", "cold_install_executed",
                                               "verify_extras_inventoried")), "Incomplete DEV61 build")
    build = result["build"]
    require(build["python"] == "3.12.16" and build["source_files"] == 1699
            and all(build[k] == runtime[k] for k in ("source_sha256", "wheel_sha256", "sdist_sha256"))
            and all(build[k] is True for k in ("byte_reproducible_after_mtime_and_mode_changes",
                                               "direct_and_sdist_wheels_identical", "wheel_record_verified",
                                               "sdist_round_trip_identical"))
            and build["distribution_rights_approved"] is False and build["release_authorized"] is False,
            "Build did not reproduce the pinned distribution")
    require(result["records"].keys() == RECORDS, "Incomplete or unexpected build record selection")
    records = {}
    for name, expected in result["records"].items():
        require(PurePosixPath(name).name == name, "Invalid record path")
        records[name] = read(directory, name)
        require(digest(records[name]) == expected, f"Changed build record {name}")
    for name, key in (("archive-review.json", "archive_review_sha256"), ("wheel-files.json", "wheel_files_sha256")):
        require(digest(records[name]) == evidence[key], f"Different manifest in {name}")
    require(digest(records["source-files.json"]) == runtime["source_sha256"]
            and parse(records["build-check.json"]) == build | {"wheel_files": parse(records["wheel-files.json"])},
            "Different source manifest or build summary")
    profiles = parse(records["profiles.json"])
    versions = {k: v["version"] for k, v in inventory["packages"].items()}
    require(profiles["verify"] == versions and profiles["runtime"] ==
            {k: v["version"] for k, v in inventory["packages"].items() if v["role"] == "runtime"},
            "Wrong package versions")
    require(parse(records["notices.json"]) == get("release/evidence/notices.json"), "Notice inventory differs")
    schema = parse(records["schema-validation.json"])
    require(schema["validated"] is True and schema["sbom_sha256"] == digest(records["sbom.cdx.json"])
            and schema["schema_sha256"] == get("release/evidence/schema-validation.json")["schema_sha256"],
            "Missing build schema validation")
    sbom = parse(records["sbom.cdx.json"])
    compare_sbom(sbom, versions, runtime)
    check_dependency_files(parse(records["dependency-files.json"]), sbom)
    binaries = {}
    for filename, key in zip(names(runtime), ("wheel_sha256", "sdist_sha256")):
        for route in ("0", "1", "checkout", "from-sdist"):
            data = read(directory, f"{route}/{filename}")
            require(digest(data) == runtime[key], f"Changed artifact in {route}/{filename}")
        binaries["runtime/" + filename] = data
    archives = check_archives(*binaries.values(), parse(records["archive-review.json"]),
                              parse(records["wheel-files.json"]))
    installs = check_install(records, runtime)
    installs["candidate_sha256"] = digest(raw)
    installs["build_sbom_sha256"] = digest(records["sbom.cdx.json"])
    # Do not place arbitrary files or process logs from the build directory in the bundle.
    return {**binaries, "ARCHIVE_CONTENTS_COMPLIANCE_RECEIPT.json": canonical(archives),
            "COLD_INSTALL_CLI_API_WORKFLOW_RECEIPTS/summary.json": canonical(installs),
            "RUNTIME_WHEEL_AND_WORKER_MANIFEST.json": canonical(inventory)}
