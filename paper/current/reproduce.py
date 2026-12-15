"""Recompute the revised paper tables from a matching installation outside the tree."""
import difflib
from hashlib import sha256
from importlib.metadata import distribution
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TABLES = dict(probe=16, forecast=82, conditioning=6, bridge=24, clock=135, interval=24)


def check_install():
    import ffbbp
    manifest = json.loads((ROOT / "verification/maintenance/source.json").read_bytes())
    dist = distribution("ffbbp-runtime")
    if dist.version != manifest["version"] or ffbbp.__version__ != dist.version:
        raise ValueError("Install the corrected package from the repository root")
    if Path(ffbbp.__file__).resolve() != Path(dist.locate_file("ffbbp/__init__.py")).resolve():
        raise ValueError("Wrong imported package")
    for path, hashes in manifest["changed"].items():
        if path.startswith(("ffbbp/", "ffbbp_research_reference/")) and path.endswith(".py"):
            if sha256(dist.locate_file(path).read_bytes()).hexdigest() != hashes["after"]:
                raise ValueError(f"Installed source differs from the correction manifest at {path}")


def main():
    check_install()
    with tempfile.TemporaryDirectory(prefix="FFBBP paper ") as tmp:
        def run(script, *args):
            return subprocess.check_output([sys.executable, "-I", "-B", HERE/script, *args],
                                           cwd=tmp, encoding="utf-8")
        for study, count in TABLES.items():
            stem = f"paper_{study}_check"
            args = [] if study in ("probe", "bridge") else ["--repo", ROOT]
            actual = run(stem+".py", *args)
            expected = (HERE / (stem+".tsv")).read_text(encoding="utf-8")
            if actual != expected or len(actual.splitlines()) != count+1:
                diff = difflib.unified_diff(expected.splitlines(),actual.splitlines(),n=1)
                raise ValueError(stem+" differs\n"+"\n".join(diff)[:1000])
            print(f"{study}: {count} rows reproduced", flush=True)
        if run("figures.py") != (HERE / "coordinates.tex").read_text(encoding="utf-8"):
            raise ValueError("Figure data differ")
        print("All four figures match the recomputed tables.")


if __name__ == "__main__":
    for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[key] = "1"
    main()
