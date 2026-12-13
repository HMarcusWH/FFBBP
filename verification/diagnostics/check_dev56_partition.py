"""Check the DEV56 candidate inventory and two-cell example, optionally in Lean."""

import argparse
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = "dd9ab7bdc8acd786d8ec5b7836f4d62142b57d528662a6d51e96e7dde50c73ac"


def inventory():
    source = HERE / "Dev56Partition.lean.in"
    report = HERE.parent / "evidence" / "DEV56_PARTITION_EXPECTED.txt"
    if source.resolve() != source or report.resolve() != report:
        raise ValueError("redirected DEV56 input")
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != SOURCE:
        raise ValueError("changed partition candidate")
    body = raw.decode()
    decls = re.findall(r"^(def|theorem) (\w+)", body, re.M)
    names = ["FFBBP.Dev56Partition." + name for _, name in decls]
    if (len(set(names)) != 24 or sum(k == "theorem" for k, _ in decls) != 14
            or re.findall(r"^#print axioms (\S+)$", body, re.M) != names):
        raise ValueError("incomplete or unordered partition inventory")
    expected = "".join(f"'{name}' does not depend on any axioms\n" for name in names).encode()
    if report.read_bytes() != expected:
        raise ValueError("changed expected axiom report")
    return raw, expected


def example():
    sys.path.insert(0, str(HERE))
    from dev55_partition_bounds import posterior_bounds
    from dev56_certificate import _optimum, verify_bounds

    # Each vertex of a 1/4-grid mass box intersected with the probability
    # simplex is on this grid. Enumerate all points, including ties.
    grid = [F(i, 4) for i in range(5)]
    intervals = [(a, b) for a in grid for b in grid if a <= b]
    weights = [w for w in product(grid, repeat=3) if sum(w) == 1]
    checked = refused = 0
    for box in product(intervals, repeat=3):
        choices = [w for w in weights if all(a <= x <= b for x, (a, b) in zip(w, box))]
        for c in ((-3, 1, 7), (2, 2, -1), (0, 0, 0)):
            values = [sum(x * y for x, y in zip(w, c)) for w in choices]
            for maximum, oracle in ((False, min), (True, max)):
                try:
                    value = _optimum(box, c, maximum)
                except ValueError:
                    if values:
                        raise
                    refused += 1
                else:
                    if not values or value != oracle(values):
                        raise ValueError("wrong pivot certificate")
                    checked += 1
    if (checked, refused) != (11844, 8406):
        raise ValueError("incomplete pivot grid")

    # twoCell's sharp endpoints are 5/20 and 18/20. Bisection must return
    # the nearest enclosing dyadic values at each requested resolution.
    masses = [(F(1, 4), F(3, 4))] * 2
    for steps in (1, 2, 7, 48, 128):
        result = posterior_bounds(masses, [(1, 2), (2, 3)], [(0, 0), (1, 1)], steps)
        verify_bounds(masses, [(1, 2), (2, 3)], [(0, 0), (1, 1)], result)
        if result["evidence"] != (F(5, 4), F(11, 4)):
            raise ValueError("two-cell evidence changed")
        lo, hi = result["posterior"]
        unit = F(1, 2**steps)
        if not (0 <= F(5, 20) - lo < unit and 0 <= hi - F(18, 20) < unit
                and (lo / unit).denominator == (hi / unit).denominator == 1):
            raise ValueError("two-cell posterior changed")


def compile_candidate(raw, expected):
    build = ROOT / ".lake"
    if not build.is_dir() or build.is_symlink():
        raise ValueError("build the pinned FFBBP library first")
    with TemporaryDirectory(prefix="partition-", dir=build) as directory:
        src = Path(directory) / "Dev56Partition.lean"
        src.write_bytes(raw)
        result = subprocess.run(
            ["lake", "env", "lean", "-DwarningAsError=true", src.relative_to(ROOT)],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
        )
        sys.stdout.buffer.write(result.stdout)
        sys.stdout.buffer.flush()
        result.check_returncode()
        if result.stdout != expected:
            raise ValueError("partition axiom report mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", action="store_true", help="compile in a temporary staging area")
    args = parser.parse_args()
    raw_source, expected_report = inventory()
    example()
    if args.lean:
        compile_candidate(raw_source, expected_report)
    else:
        print("DEV56 inventory, pivot grid and two-cell arithmetic passed. Lean compilation was not requested.")
