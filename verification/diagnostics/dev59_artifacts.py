"""Check preserved GitHub captures and safely extract a named verified archive."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import zipfile

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "verification/evidence/DEV59_BASELINE_ARTIFACTS.json"
IDS = {16741378925, 16723614735, 16721622724, 16722893786, 16720539132,
       16728370737, 16727868747, 16724227841, 16721729106, 16752277612,
       16730065604, 16728067084, 16725687180, 16724527761, 16779322533,
       16772860295, 16784121608, 16783721631, 16783476917, 16766853153,
       16765716981}
RUNS = {49196448098, 49196448093, 49196448094, 49196448127, 49306507842, 49306507851}
HEAD = "1647b2cd57d85db947011cd7122ea8704bf4b84b"
MERGE = "891fd00b48b9e2fcade398e4be4b1e5f7effff4b"
TREE = "20b036e98ffcdfc4f1f08cf29b849675ea7a3019"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def members(z):
    infos = z.infolist()
    require(len(infos) == len({x.filename for x in infos}) and 0 < len(infos) < 1000,
            "duplicate or excessive capture members")
    require(sum(x.file_size for x in infos) < 256 * 1024 * 1024, "capture expansion limit")
    for info in infos:
        path = PurePosixPath(info.filename)
        require(not path.is_absolute() and path.as_posix() == info.filename and
                all(x not in {"", ".", ".."} for x in path.parts) and
                "\\" not in info.filename and ":" not in info.filename,
                "unsafe capture path")
        require(not info.is_dir() and stat.S_IFMT(info.external_attr >> 16) in (0, stat.S_IFREG),
                "nonregular capture member")
        require(not info.filename.endswith((".sqlite", ".sqlite3", ".db", ".pem", ".key")),
                "restricted artifact type")
        require(not info.filename.endswith(".jsonl") or
                info.filename in {"candidate-native.jsonl", "strict-native.jsonl"},
                "only mathematical constant inventories are published as JSONL")
    return infos


def check():
    record = json.loads(RECORD.read_bytes())
    require(record["schema"] == "FFBBP_DEV59_BASELINE_ARTIFACTS_V1" and
            record["repository"] == "HMarcusWH/FFBBP" and record["reviewed_head"] == HEAD and
            record["merged_head"] == MERGE and record["common_tree"] == TREE,
            "capture lineage changed")
    rows = record["artifacts"]
    require(len(rows) == len(IDS) == record["archive_count"] and {x["id"] for x in rows} == IDS,
            "capture selection changed")
    total = 0
    for row in rows:
        name = f"verification/evidence/dev59_baseline_artifacts/{row['id']}.zip"
        require(row["path"] == name and row["locally_verified"] is True, "capture path changed")
        path = ROOT / name
        require(path.is_file() and not path.is_symlink(), "missing or linked capture")
        require(row["workflow_run"]["id"] in RUNS and row["workflow_run"]["head_sha"] in {HEAD, MERGE},
                "unreviewed capture execution")
        actual = sha(path)
        require(row["digest"] == "sha256:" + actual == "sha256:" + row["local_sha256"] and
                path.stat().st_size == row["size_in_bytes"] == row["local_bytes"], "capture bytes differ")
        with zipfile.ZipFile(path) as archive:
            for info in members(archive):
                archive.read(info)  # CRC validation, without executing any member.
        total += path.stat().st_size
    require(total == record["total_zip_bytes"] and record["observations_reexecuted"] is False and
            record["independent_acceptance"] is record["release_authorized"] is False,
            "capture accounting or scope changed")
    return record


def extract(artifact_id, destination, checked=None):
    record = check() if checked is None else checked
    row, = [x for x in record["artifacts"] if x["id"] == artifact_id]
    destination = Path(destination)
    require(not destination.exists() and not destination.is_symlink(), "new extraction destination required")
    destination.mkdir(parents=True, mode=0o700)
    with zipfile.ZipFile(ROOT / row["path"]) as archive:
        for info in members(archive):
            path = destination / info.filename
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(archive.read(info))
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    result = check()
    print(json.dumps({key: result[key] for key in ("archive_count", "total_zip_bytes", "observations_reexecuted", "release_authorized")}, sort_keys=True))
