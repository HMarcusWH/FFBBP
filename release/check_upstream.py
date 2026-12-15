"""Recheck index and wheel hashes for the 42-package DEV61 verification profile.

This optional command uses only public PyPI release metadata and wheels. It
does not install, execute or extract the distributions. The offline release
verifier needs only the recorded results.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import re
import sys
import time
from urllib.parse import urlparse
from urllib.request import urlopen
from zipfile import ZipFile

EVIDENCE = Path(__file__).resolve().parent / "evidence"


def fetch(url, host, limit):
    def trusted(value):
        parts = urlparse(value)
        return parts.scheme == "https" and parts.netloc == host

    if not trusted(url):
        raise ValueError(f"Unexpected origin {url!r}")
    for attempt in range(3):
        try:
            with urlopen(url, timeout=60) as response:
                if not trusted(response.geturl()):
                    raise ValueError("Unexpected final origin")
                buffer = BytesIO()
                while block := response.read(256 << 10):
                    if buffer.tell() + len(block) > limit:
                        raise ValueError("Oversized download")
                    buffer.write(block)
                return buffer.getvalue()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def compare(name, notices, cold, binary):
    version = notices["version"]
    if not re.fullmatch(r"[a-z0-9-]+", name) or not re.fullmatch(r"[a-zA-Z0-9.+]+", version):
        raise ValueError("Unexpected name or version")
    index = f"https://pypi.org/pypi/{name}/{version}/json"
    metadata = json.loads(fetch(index, "pypi.org", 8 << 20))
    if metadata["info"]["version"] != version:
        raise ValueError(f"Version mismatch for {name}")
    # Every build/test-only distribution in this profile has a universal wheel.
    choices = [f for f in metadata["urls"] if f["packagetype"] == "bdist_wheel"
               and (f["filename"] == cold["filename"] if cold else
                    f["filename"].endswith("-none-any.whl"))]
    if len(choices) != 1 or choices[0]["yanked"]:
        raise ValueError(f"Missing, ambiguous or yanked wheel for {name}")
    item = choices[0]
    digest = item["digests"]["sha256"]
    if cold and (cold["sha256"] != digest or cold["version"] != version):
        raise ValueError(f"Cold-install receipt differs for {name}")
    raw = fetch(item["url"], "files.pythonhosted.org", 90 << 20)
    if sha256(raw).hexdigest() != digest or len(raw) != item["size"]:
        raise ValueError(f"Wheel digest or size mismatch for {name}")
    candidates = notices["notice_candidates_sha256"]
    with ZipFile(BytesIO(raw)) as wheel:
        if len(set(wheel.namelist())) != len(wheel.namelist()):
            raise ValueError(f"Ambiguous wheel for {name}")
        for path, expected in (candidates | binary).items():
            if wheel.getinfo(path).file_size > 90 << 20:
                raise ValueError(f"Oversized wheel member {path}")
            check = sha256()
            with wheel.open(path) as source:
                while block := source.read(256 << 10):
                    check.update(block)
            if check.hexdigest() != expected:
                raise ValueError(f"File mismatch in {name} for {path}")
    return {"version": version, "filename": item["filename"], "sha256": digest,
            "size": len(raw), "index": index, "notice_files_matched": len(candidates),
            "binary_files_matched": len(binary), "cold_install": bool(cold)}


def run():
    notices = json.loads((EVIDENCE / "notices.json").read_bytes())
    cold = json.loads((EVIDENCE / "cold-wheels.json").read_bytes())
    if not (len(notices) == 42 and len(cold) == 28 and cold.keys() < notices.keys()):
        raise ValueError("Unexpected dependency selection")
    binary = json.loads((EVIDENCE / "BINARY_DEPENDENCY_SCAN_RECEIPTS" / "installed-files.json").read_bytes())
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = {k: pool.submit(compare, k, v, cold.get(k), binary["files"].get(k, {})) for k, v in notices.items()}
        return {k: job.result() for k, job in jobs.items()}


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("Usage: python -I -B release/check_upstream.py")
    print(json.dumps(run(), sort_keys=True, indent=2))
