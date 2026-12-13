"""Rebuild the research distribution and emit scoped source/dependency evidence.

The build check needs the pinned runtime/requirements-build.txt environment.
The SBOM records installed dependency bytes and metadata declarations. It does
not certify upstream wheel provenance, licenses or redistribution permission.
Outputs are always written to a new directory outside the repository.
"""
from __future__ import annotations

import argparse
import ast
import base64
from collections import Counter
import csv
from email.parser import BytesParser
import hashlib
from importlib import metadata
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile

from packaging.requirements import Requirement
from packaging.markers import default_environment
from packaging.utils import canonicalize_name
from packaging.specifiers import SpecifierSet

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = ROOT / "runtime/source"
SCHEMA_COMMIT = "c320fc0f0b46873864927d9d5684eea7ba439728"
SCHEMA_PINS = {
    "bom-1.5.schema.json": "067f7824b08653839ea050ae9e09ca48375eadc2652b0e2a299476e7db90335b",
    "spdx.schema.json": "4f6e2b05c05d26a4f2dc5879fbc2fca94b0a28db46289d0c51345621b71cfbfc",
    "jsf-0.82.schema.json": "8bae002c25e723db7ee1f26afde680ae1a2b1a8f6b4b4b0fd65dc3becb090aae",
}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def source_inventory(source):
    result = {}
    for p in sorted(source.rglob("*")):
        rel = p.relative_to(source)
        if "__pycache__" in rel.parts or ".pytest_cache" in rel.parts:
            continue
        if p.is_symlink():
            raise ValueError("linked source input")
        if p.is_file():
            result[rel.as_posix()] = sha(p.read_bytes())
    return result


def wheel_members(path):
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names) or archive.testzip():
            raise ValueError("invalid or duplicate wheel member")
        if any(Path(n).is_absolute() or ".." in Path(n).parts or n.endswith("/") for n in names):
            raise ValueError("unexpected wheel path")
        records = [name for name in names if name.endswith(".dist-info/RECORD")]
        if len(records) != 1:
            raise ValueError("expected one wheel RECORD")
        record = records[0]
        rows = list(csv.reader(io.StringIO(archive.read(record).decode("utf-8"))))
        if len(rows) != len(names) or len({r[0] for r in rows}) != len(rows):
            raise ValueError("incomplete or duplicate wheel RECORD")
        if {r[0] for r in rows} != set(names):
            raise ValueError("wheel RECORD membership mismatch")
        for name, digest, size in rows:
            raw = archive.read(name)
            if name == record:
                if digest or size:
                    raise ValueError("RECORD must not hash itself")
                continue
            expected = "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).rstrip(b"=").decode("ascii")
            if digest != expected or str(len(raw)) != size:
                raise ValueError("wheel RECORD digest mismatch")
        return {name: sha(archive.read(name)) for name in sorted(names)}


def build(source, output, log):
    output.mkdir()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env.pop("SOURCE_DATE_EPOCH", None)
    code = "from setuptools import build_meta; build_meta.build_sdist(%r); build_meta.build_wheel(%r)" % (str(output), str(output))
    result = subprocess.run([sys.executable, "-B", "-c", code], cwd=source, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log.write_bytes(result.stdout)
    if result.returncode:
        raise ValueError("distribution build failed; see " + log.name)
    wheel, = output.glob("*.whl")
    sdist, = output.glob("*.tar.gz")
    return wheel, sdist


def check_build(source, out):
    pins = source_inventory(source)
    if not pins:
        raise ValueError("empty source")
    (out / "source-files.json").write_bytes(canonical(pins))
    with tempfile.TemporaryDirectory(prefix="ffbbp-distribution-") as temp:
        work = Path(temp)
        wheels, sdists = [], []
        for index in range(2):
            stage = work / ("source" + str(index))
            shutil.copytree(source, stage, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
            if source_inventory(stage) != pins:
                raise ValueError("source changed while copying")
            for path in stage.rglob("*"):
                if path.is_file():
                    # Intentionally vary mtimes and mode, preserving all bytes.
                    epoch = 1000000000 + index * 100000
                    os.utime(path, (epoch, epoch))
                    path.chmod(0o644 if index == 0 else 0o600)
            wheel, sdist = build(stage, out / str(index), out / ("build-" + str(index) + ".log"))
            wheels.append(wheel)
            sdists.append(sdist)
        if sdists[0].read_bytes() != sdists[1].read_bytes():
            raise ValueError("source distribution is not byte reproducible")
        if wheels[0].read_bytes() != wheels[1].read_bytes():
            raise ValueError("wheel is not byte reproducible")
        with tarfile.open(sdists[0]) as archive:
            entries = archive.getmembers()
            if any(not (m.isfile() or m.isdir()) for m in entries):
                raise ValueError("unexpected source distribution member type")
            if len({m.name for m in entries}) != len(entries):
                raise ValueError("duplicate source distribution member")
            archive.extractall(work / "from-sdist", filter="data")
        extracted, = (work / "from-sdist").iterdir()
        rebuilt_wheel, rebuilt_sdist = build(extracted, out / "from-sdist", out / "build-from-sdist.log")
        expected = wheel_members(wheels[0])
        if expected != wheel_members(rebuilt_wheel):
            raise ValueError("source-distribution wheel payload differs")
        if wheels[0].read_bytes() != rebuilt_wheel.read_bytes():
            raise ValueError("source-distribution wheel bytes differ")
        if sdists[0].read_bytes() != rebuilt_sdist.read_bytes():
            raise ValueError("source-distribution round trip differs")
    record = {"schema": "FFBBP_DEV54_DISTRIBUTION_CHECK_V1", "source_sha256": sha(canonical(pins)),
              "source_files": len(pins), "wheel_members": len(expected),
              "wheel_sha256": sha(wheels[0].read_bytes()), "sdist_sha256": sha(sdists[0].read_bytes()),
              "byte_reproducible_after_mtime_and_mode_changes": True,
              "sdist_round_trip_identical": True, "direct_and_sdist_wheels_identical": True,
              "wheel_record_verified": True, "wheel_files": expected,
              "python": sys.version.split()[0],
              "build_packages": {name: metadata.version(name) for name in ("setuptools", "wheel", "packaging")},
              "runner_sha256": sha(Path(__file__).read_bytes()), "release_authorized": False,
              "distribution_rights_approved": False}
    (out / "build-check.json").write_bytes(canonical(record))
    return record


def lock_versions(paths):
    found = {}
    for path in paths:
        for line in path.read_text().splitlines():
            line = line.partition("#")[0].strip()
            if not line:
                continue
            match = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9_.-]*)==([A-Za-z0-9_.+!-]+)", line)
            if not match:
                raise ValueError("SBOM needs exact dependency pins, not requirement expressions")
            name = re.sub(r"[-_.]+", "-", match[1]).lower()
            if name in found and found[name] != match[2]:
                raise ValueError("conflicting dependency lock")
            found[name] = match[2]
    return dict(sorted(found.items()))


def installed_component(name, version):
    dist = metadata.distribution(name)
    if dist.version != version:
        raise ValueError("installed dependency differs from lock: " + name)
    if not dist.files:
        raise ValueError("installed distribution has no file inventory: " + name)
    files = {}
    for entry in dist.files:
        if "__pycache__" in entry.parts or entry.suffix == ".pyc":
            continue
        path = dist.locate_file(entry)
        if path.is_symlink() or not path.is_file():
            raise ValueError("missing or linked installed dependency member: " + name + "/" + str(entry))
        files[str(entry)] = sha(path.read_bytes())
    info = dist.metadata
    license_fields = {key: info.get_all(key, []) for key in ("License-Expression", "License-File", "License")}
    license_fields["Classifier"] = [value for value in info.get_all("Classifier", []) if value.startswith("License ::")]
    component = {"type": "library", "name": name, "version": version,
                 "bom-ref": "pkg:pypi/" + name + "@" + version,
                 "purl": "pkg:pypi/" + name + "@" + version,
                 "properties": [
                    {"name": "ffbbp:installed-file-manifest-sha256", "value": sha(canonical(files))},
                    {"name": "ffbbp:installed-file-count", "value": str(len(files))},
                    {"name": "ffbbp:license-metadata-sha256", "value": sha(canonical(license_fields))},
                    {"name": "ffbbp:license-review", "value": "UNREVIEWED_METADATA_DECLARATION"},
                    {"name": "ffbbp:upstream-wheel-provenance", "value": "NOT_ESTABLISHED_BY_INSTALLED_FILES"}]}
    if info.get("License-Expression"):
        component["properties"].append({"name": "ffbbp:declared-license-expression", "value": info["License-Expression"]})
    return component, files


def expected_payload(source):
    configuration = tomllib.loads((source / "pyproject.toml").read_text())["tool"]["setuptools"]
    tree = ast.parse((source / "wheel_build.py").read_text())
    allowed = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "MODULES" for target in node.targets):
            allowed = ast.literal_eval(node.value)
    if allowed is None:
        raise ValueError("missing explicit helper module allowlist")
    payload = {}
    for package in configuration["packages"]:
        directory = source / configuration.get("package-dir", {}).get(package, package.replace(".", "/"))
        modules = list(directory.glob("*.py")) if package in {"ffbbp", "ffbbp_research_reference"} else []
        if package in allowed:
            modules = [directory / (name + ".py") for name in sorted(allowed[package])]
        members = {path.name: path for path in modules}
        for pattern in configuration.get("package-data", {}).get(package, []):
            matches = list(directory.glob(pattern))
            if not matches:
                raise ValueError("missing package data input")
            members.update({path.relative_to(directory).as_posix(): path for path in matches})
        for name, path in members.items():
            if not path.is_file() or path.is_symlink():
                raise ValueError("missing or linked package payload")
            payload[package.replace(".", "/") + "/" + name] = sha(path.read_bytes())
    return payload


def verify_project_metadata(project, info):
    if (info["Name"], info["Version"]) != (project["name"], project["version"]):
        raise ValueError("wheel metadata differs from source project")
    source_python = SpecifierSet(project.get("requires-python", ""))
    wheel_python = SpecifierSet(info.get("Requires-Python", ""))
    if source_python != wheel_python:
        raise ValueError("wheel Python requirement differs from source project")
    optional = project.get("optional-dependencies", {})
    source_extras = sorted(canonicalize_name(extra) for extra in optional)
    if sorted(info.get_all("Provides-Extra", [])) != source_extras:
        raise ValueError("wheel optional extras differ from source project")
    expected = [str(Requirement(expression)) for expression in project.get("dependencies", [])]
    for extra, expressions in optional.items():
        for expression in expressions:
            requirement = Requirement(expression)
            from packaging.markers import Marker
            marker = ("(" + str(requirement.marker) + ") and " if requirement.marker else "")
            requirement.marker = Marker(marker + 'extra == "' + canonicalize_name(extra) + '"')
            expected.append(str(requirement))
    observed = [str(Requirement(expression)) for expression in info.get_all("Requires-Dist", [])]
    if Counter(observed) != Counter(expected):
        raise ValueError("wheel dependency metadata differs from source project")


def dependency_graph(project, pins, extras=()):
    """Resolve metadata edges for the selected installed profile, not all extras."""
    optional = project.get("optional-dependencies", {})
    if len(set(extras)) != len(extras) or any(extra not in optional for extra in extras):
        raise ValueError("unknown or repeated project extra")
    root_requirements = list(project.get("dependencies", []))
    for extra in extras:
        root_requirements.extend(optional[extra])
    activated = {name: set() for name in pins}
    active_environment = default_environment()

    def admit(expression, active_extras):
        requirement = Requirement(expression)
        if requirement.marker and not any(requirement.marker.evaluate({**active_environment, "extra": extra})
                                          for extra in ("", *sorted(active_extras))):
            return None
        name = canonicalize_name(requirement.name)
        if name not in pins:
            raise ValueError("SBOM lock omits an active dependency: " + name)
        if not requirement.specifier.contains(pins[name], prereleases=True):
            raise ValueError("SBOM dependency version violates metadata: " + str(requirement))
        activated[name].update(requirement.extras)
        return name

    root_names = {name for expression in root_requirements if (name := admit(expression, extras)) is not None}
    metadata_requirements = {name: metadata.distribution(name).requires or [] for name in pins}
    edges = {}
    while True:
        previous = {name: frozenset(values) for name, values in activated.items()}
        for name, expressions in metadata_requirements.items():
            edges[name] = {dependency for expression in expressions
                           if (dependency := admit(expression, activated[name])) is not None}
        if previous == {name: frozenset(values) for name, values in activated.items()}:
            break
    return root_names, edges, active_environment, {name: sorted(values) for name, values in activated.items() if values}


def validate_sbom(document, schema_dir):
    from jsonschema import Draft7Validator
    from referencing import Registry, Resource
    registry = Registry()
    schemas = {}
    for name, digest in SCHEMA_PINS.items():
        raw = (schema_dir / name).read_bytes()
        if sha(raw) != digest:
            raise ValueError("official CycloneDX schema digest mismatch: " + name)
        schema = json.loads(raw)
        registry = registry.with_resource(schema["$id"], Resource.from_contents(schema))
        schemas[name] = schema
    schema = schemas["bom-1.5.schema.json"]
    Draft7Validator.check_schema(schema)
    errors = list(Draft7Validator(schema, registry=registry).iter_errors(document))
    if errors:
        raise ValueError("CycloneDX schema validation failed: " + errors[0].json_path + " " + errors[0].message)
    return {"validated": True, "schema_repository": "https://github.com/CycloneDX/specification",
            "schema_commit": SCHEMA_COMMIT, "schema_sha256": SCHEMA_PINS,
            "schema_version": "1.5", "validator_version": metadata.version("jsonschema"),
            "sbom_sha256": sha(canonical(document))}


def sbom(source, wheel, locks, out, extras=(), schema_dir=None):
    files = wheel_members(wheel)
    observed_payload = {name: digest for name, digest in files.items() if ".dist-info/" not in name}
    if observed_payload != expected_payload(source):
        raise ValueError("wheel payload differs from the declared source payload")
    with zipfile.ZipFile(wheel) as archive:
        metaname, = [name for name in files if name.endswith(".dist-info/METADATA")]
        info = BytesParser().parsebytes(archive.read(metaname))
    project = tomllib.loads((source / "pyproject.toml").read_text())["project"]
    verify_project_metadata(project, info)
    pins = lock_versions(locks)
    components, manifests = [], {}
    for name, version in pins.items():
        component, manifest = installed_component(name, version)
        components.append(component)
        manifests[name] = manifest
    source_files = source_inventory(source)
    reference = "pkg:pypi/" + project["name"] + "@" + project["version"]
    root = {"type": "application", "name": project["name"], "version": project["version"], "bom-ref": reference,
            "hashes": [{"alg": "SHA-256", "content": sha(wheel.read_bytes())}],
            "properties": [
                {"name": "ffbbp:artifact-kind", "value": "RESEARCH_WHEEL"},
                {"name": "ffbbp:project-license", "value": "NOASSERTION"},
                {"name": "ffbbp:redistribution-approval", "value": "UNRESOLVED"},
                {"name": "ffbbp:source-manifest-sha256", "value": sha(canonical(source_files))},
                {"name": "ffbbp:dependency-scope", "value": "EXACT_LOCKED_INSTALLED_PROFILE; NOT_NATIVE_PORTFOLIO"}]}
    # No timestamp or random serial number: the same inputs produce the same BOM.
    direct_names, edges, marker_environment, activated_extras = dependency_graph(project, pins, extras)
    references = {c["name"]: c["bom-ref"] for c in components}
    graph = [{"ref": reference, "dependsOn": sorted(references[name] for name in direct_names)}]
    graph.extend({"ref": references[name], "dependsOn": sorted(references[dependency] for dependency in edges[name])}
                 for name in sorted(pins))
    root["properties"].extend([
        {"name": "ffbbp:activated-project-extras", "value": json.dumps(sorted(extras))},
        {"name": "ffbbp:dependency-graph-scope", "value": "ACTIVE_METADATA_REQUIREMENTS_FOR_SELECTED_INSTALLED_PROFILE"}])
    document = {"bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
                "metadata": {"component": root}, "components": components,
                "dependencies": graph,
                "properties": [{"name": "ffbbp:lock-file-sha256", "value": json.dumps(sorted(({"name": p.name, "sha256": sha(p.read_bytes())} for p in locks), key=lambda row: (row["name"], row["sha256"])), sort_keys=True)},
                               {"name": "ffbbp:dependency-files-sha256", "value": sha(canonical(manifests))},
                               {"name": "ffbbp:release-authorized", "value": "false"},
                               {"name": "ffbbp:dependency-marker-environment", "value": json.dumps(marker_environment, sort_keys=True)},
                               {"name": "ffbbp:activated-dependency-extras", "value": json.dumps(activated_extras, sort_keys=True)}]}
    validation = validate_sbom(document, schema_dir) if schema_dir is not None else {"validated": False}
    (out / "schema-validation.json").write_bytes(canonical(validation))
    (out / "sbom.cdx.json").write_bytes(canonical(document))
    (out / "dependency-files.json").write_bytes(canonical(manifests))
    (out / "source-files.json").write_bytes(canonical(source_files))
    (out / "wheel-files.json").write_bytes(canonical(files))
    return {"components": len(components), "dependency_edges": sum(len(row["dependsOn"]) for row in graph),
            "schema_validated": validation["validated"], "sbom_sha256": sha(canonical(document)),
            "dependency_files_sha256": sha(canonical(manifests)), "wheel_sha256": sha(wheel.read_bytes()),
            "project_license": "NOASSERTION", "redistribution_approved": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check-build", "sbom"))
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--lock", action="append", type=Path, default=[])
    parser.add_argument("--project-extra", action="append", default=[], help="activate a named optional project dependency set")
    parser.add_argument("--schema-dir", type=Path, help="directory containing the three pinned official CycloneDX 1.5 schemas")
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    out = args.out.resolve()
    if out.exists() or out.is_relative_to(ROOT) or out.is_relative_to(source):
        parser.error("use a new output directory outside the repository and source")
    out.mkdir(parents=True, mode=0o700)
    if args.command == "check-build":
        result = check_build(source, out)
        result = {k: v for k, v in result.items() if k != "wheel_files"}
    else:
        if args.wheel is None or not args.lock:
            parser.error("sbom requires --wheel and one or more --lock files")
        result = sbom(source, args.wheel.resolve(strict=True), args.lock, out, args.project_extra, args.schema_dir)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, TypeError, metadata.PackageNotFoundError,
            zipfile.BadZipFile, tarfile.TarError) as exc:
        raise SystemExit("Distribution verification refused: " + str(exc))
