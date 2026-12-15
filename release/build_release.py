"""Build and verify a local DEV62 candidate without publishing it."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory import ROOT, digest, require
from verify_release import BUNDLE, canonical_zip, expected_files, verify_zip


def build(distribution, out):
    out = out.resolve()
    require(not out.exists() and not out.is_relative_to(ROOT)
            and not out.is_relative_to(distribution.resolve()), "Use a new output directory outside both inputs")
    files = expected_files(distribution)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "candidate"
        stage.mkdir(mode=0o700)
        archive = stage / BUNDLE
        archive.write_bytes(canonical_zip(files))
        verify_zip(archive, files)
        checksum = f"{digest(archive.read_bytes())}  {BUNDLE}\n"
        (stage / "SHA256SUMS").write_bytes(checksum.encode("ascii"))
        stage.rename(out)
    return checksum


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--distribution", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(build(args.distribution, args.out), end="")
