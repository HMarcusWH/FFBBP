"""Reconcile both package payloads with the declared source and generated metadata."""
from __future__ import annotations

from pathlib import PurePosixPath
import tarfile
from zipfile import ZipFile

import dev54_distribution as dist


def review(stage, wheel, sdist):
    source = dist.source_inventory(stage)
    observed = dist.wheel_members(wheel)
    payload = dist.expected_payload(stage)
    if {n: v for n, v in observed.items() if ".dist-info/" not in n} != payload:
        raise ValueError("unapproved wheel payload")
    meta = wheel.name.removesuffix("-py3-none-any.whl") + ".dist-info/"
    if observed.keys() - payload.keys() != {
        meta + n for n in ("METADATA", "RECORD", "WHEEL", "entry_points.txt", "top_level.txt")
    }:
        raise ValueError("unexpected wheel metadata")
    files = {"MANIFEST.in", "pyproject.toml", "wheel_build.py", "setup.cfg"}
    for n in payload:
        files.add(n.replace("ffbbp/_assets/frozen/", "frozen/")
                   .replace("ffbbp/_assets/records/", "runtime_fixtures/")
                   .replace("ffbbp/_commands/", "scripts/"))
    generated = {"PKG-INFO"} | {
        "ffbbp_runtime.egg-info/" + n for n in ("PKG-INFO", "SOURCES.txt", "dependency_links.txt",
                                              "entry_points.txt", "requires.txt", "top_level.txt")
    }
    tar_members = {}
    prefix = sdist.name.removesuffix(".tar.gz") + "/"
    with tarfile.open(sdist) as archive:
        for info in archive:
            if info.isdir():
                continue
            name = info.name.removeprefix(prefix)
            if (not info.isfile() or not info.name.startswith(prefix)
                    or name not in files | generated or name in tar_members):
                raise ValueError("unexpected sdist member")
            raw = archive.extractfile(info).read()
            if name == "setup.cfg":
                # Setuptools adds two whitespace bytes to the tracked egg_info file.
                if raw != b"[egg_info]\ntag_build = \ntag_date = 0\n\n":
                    raise ValueError("unexpected sdist setup.cfg")
            elif name in files and dist.sha(raw) != source[name]:
                raise ValueError("source bytes differ in sdist")
            tar_members[name] = dist.sha(raw)
    if tar_members.keys() != files | generated:
        raise ValueError("incomplete sdist")
    for n in ("PKG-INFO", "ffbbp_runtime.egg-info/PKG-INFO"):
        if tar_members[n] != observed[meta + "METADATA"]:
            raise ValueError("sdist and wheel metadata disagree")
    nested = {}
    for name in sorted(n for n in files if n.endswith(".zip")):
        members = {}
        with ZipFile(stage / name) as archive:
            for n in archive.namelist():
                p = PurePosixPath(n)
                if (p.is_absolute() or ".." in p.parts or n in members
                        or p.suffix not in {".py", ".h", ".cpp", ".txt", ".json", ".log", ".md", ".exit"}):
                    raise ValueError("unexpected embedded member")
                members[n] = dist.sha(archive.read(n))
        nested[name] = members
    return {"wheel_payload_members": len(payload), "sdist_members_sha256": tar_members,
            "backend_metadata": sorted(generated | {"setup.cfg"}),
            "embedded_research_archive_members": nested,
            "rights_review_complete": False, "redistribution_approved": False}
