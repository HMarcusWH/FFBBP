"""Generate and benchmark an isolated SamplingArithmetic proof candidate."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns

spec = importlib.util.spec_from_file_location("check_batch12_47", Path(__file__).with_name("check_batch12_47.py"))
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)

MODULE = "FFBBP.SamplingArithmetic"
SOURCE = "FFBBP/Foundations/SamplingArithmetic.lean"
PIN = "92971edde846884d43149af895c3bf3a2656ddd681bff8c61b34f806fef12437"

# Preserve every declaration, including the private helper. Replace only selected
# proof bodies with equalities derived using the already imported arithmetic.
BODIES = {
    "rawSumExpansion": """
  have hCross : (a * b) * (s * u) = (s * b) * (a * u) := by
    calc
      _ = (b * a) * (s * u) := congrArg (fun z : Nat => z * (s * u)) (Nat.mul_comm a b)
      _ = (b * s) * (a * u) := mulFour b a s u
      _ = _ := congrArg (fun z : Nat => z * (a * u)) (Nat.mul_comm b s)
  have hTwice : (a * b) * (s * u + s * u) = (s * b) * (a * u) + (s * b) * (a * u) :=
    (repairMulAdd (a * b) (s * u) (s * u)).trans (repairAddCongr hCross hCross)
  exact (repairMulAdd (a * b) (t * b + (s * u + s * u)) (a * v)).trans
    (repairAddCongr ((repairMulAdd (a * b) (t * b) (s * u + s * u)).trans
      (repairAddCongr (mulFour a b t b) hTwice)) (mulFour a b a v))
""",
    "varianceSumExpansion": """
  let x := s * b
  let y := a * u
  let c := x * y + x * y
  let l := (b * b) * vl
  let r := (a * a) * vk
  have hLeft : (s * s + vl) * (b * b) = x * x + l :=
    (addMul (s * s) vl (b * b)).trans
      (repairAddCongr (mulFour s s b b) (Nat.mul_comm vl (b * b)))
  have hRight : (a * a) * (u * u + vk) = y * y + r :=
    (repairMulAdd (a * a) (u * u) vk).trans
      (repairAddCongr (mulFour a a u u) (rfl : r = r))
  have hGroup : (x * x + l) + c = (x * x + c) + l := by
    calc
      _ = x * x + (l + c) := Nat.add_assoc _ _ _
      _ = l + (x * x + c) := addSwap (x * x) l c
      _ = _ := Nat.add_comm _ _
  calc
    _ = ((x * x + l) + c) + (y * y + r) :=
      repairAddCongr (repairAddCongr hLeft (rfl : c = c)) hRight
    _ = ((x * x + c) + l) + (y * y + r) :=
      congrArg (fun z : Nat => z + (y * y + r)) hGroup
    _ = ((x * x + c) + y * y) + (l + r) := addFour (x * x + c) l (y * y) r
    _ = _ := congrArg (fun z : Nat => z + (l + r)) (squareSum x y).symm
""",
    "firstStepExpand": """
  exact (repairMulAdd d (s * d) (m * p)).trans
    (repairAddCongr (repairMulAssoc d s d).symm
      ((mulSwap d m p).trans (repairMulAssoc m d p).symm))
""",
    "firstStepCollect": """
  have hStep : (n + 1) * p = n * p + p :=
    (addMul n 1 p).trans (congrArg (fun z : Nat => n * p + z) (Nat.one_mul p))
  calc
    _ = (n * p) * (m * d) + p * (m * d) :=
      repairAddCongr (repairMulAssoc (n * p) m d) (Nat.mul_comm (m * d) p)
    _ = (n * p + p) * (m * d) := (addMul (n * p) p (m * d)).symm
    _ = _ := congrArg (fun z : Nat => z * (m * d)) hStep.symm
""",
    "varianceStepExpand": """
  let z := p * q
  have hRegroup : (d * d) * ((m * m) * z) = z * ((m * d) * (m * d)) := by
    calc
      _ = ((d * d) * (m * m)) * z := (repairMulAssoc (d * d) (m * m) z).symm
      _ = z * ((d * d) * (m * m)) := Nat.mul_comm _ _
      _ = _ := congrArg (fun w : Nat => z * w)
        ((Nat.mul_comm (d * d) (m * m)).trans (mulFour m m d d))
  exact (repairMulAdd (d * d) ((d * d) * v) ((m * m) * z)).trans
    (repairAddCongr (Nat.mul_comm (d * d) ((d * d) * v)) hRegroup)
""",
    "varianceStepCollect": """
  let x := n * (p * q)
  let y := m * d
  have hRegroup : (x * (m * m)) * (d * d) = (x * y) * y := by
    calc
      _ = x * ((m * m) * (d * d)) := repairMulAssoc _ _ _
      _ = x * (y * y) := congrArg (fun z : Nat => x * z) (mulFour m m d d)
      _ = _ := (repairMulAssoc x y y).symm
  exact (repairAddCongr hRegroup (Nat.mul_comm (p * q) (y * y))).trans
    (firstStepCollect n (p * q) y y)
""",
    "empiricalVarianceRegroup": """
  calc
    _ = v * ((d * d) * n) := congrArg (fun z : Nat => v * z) (Nat.mul_comm n (d * d))
    _ = (d * d) * (v * n) := mulSwap v (d * d) n
    _ = _ := (repairMulAssoc _ _ _).symm
""",
    "empiricalVarianceCollect": """
  let x := p * q
  let y := m * m
  calc
    _ = (n * x) * (y * n) := repairMulAssoc (n * x) y n
    _ = (x * n) * (y * n) := congrArg (fun z : Nat => z * (y * n)) (Nat.mul_comm n x)
    _ = x * (n * (y * n)) := repairMulAssoc x n (y * n)
    _ = _ := congrArg (fun z : Nat => x * z) (mulSwap n y n)
""",
    "empiricalMeanCollect": """
  calc
    _ = m * (n * p) := Nat.mul_comm _ _
    _ = m * (p * n) := congrArg (fun z : Nat => m * z) (Nat.mul_comm n p)
    _ = _ := mulSwap m p n
""",
    "fairVarianceCross": """
  have hTwice : r * 2 = r + r :=
    (repairMulAdd r 1 1).trans (repairAddCongr (Nat.mul_one r) (Nat.mul_one r))
  have hFour : (r * r) * 4 = (r + r) * (r + r) :=
    (mulFour r r 2 2).trans (mulCongr hTwice hTwice)
  calc
    _ = ((r * r) * 4) * n := (repairMulAssoc (r * r) 4 n).symm
    _ = n * ((r * r) * 4) := Nat.mul_comm _ _
    _ = n * ((r + r) * (r + r)) := congrArg (fun z : Nat => n * z) hFour
    _ = _ := (Nat.one_mul _).symm
""",
}


def headers(text):
    # All public statements in this specific frozen file end in ':= by'.
    return re.findall(r"^theorem (\w+)([^:]*?:.*? := by)\n", text, re.M | re.S)


def generate(raw):
    kit.check(kit.sha(raw) == PIN, "unexpected SamplingArithmetic source")
    original = raw.decode()
    before = headers(original)
    names = [name for name, _ in before]
    kit.check(len(names) == len(set(names)) == 13 and BODIES.keys() <= set(names), "statement shape")
    result = original
    for name, statement in before:
        if name in BODIES:
            start = result.index("theorem " + name + statement) + len("theorem " + name + statement)
            end = result.index("\n\ntheorem ", start)
            result = result[:start] + BODIES[name].rstrip() + result[end:]
    kit.check(headers(result) == before and result.split("theorem exactDifference")[0] ==
              original.split("theorem exactDifference")[0], "statement or private helper changed")
    kit.check(not re.search(r"\b(?:sorry|admit|axiom|unsafe|native_decide)\b", result), "unsupported term")
    kit.check(kit.sha(result.encode()) == "94ef703f84e9b25d8d40856c27aac7041a311d21687000521a92cd6db438816f",
              "optimized sampling proof changed")
    return result.encode(), names


def benchmark(original, candidate, names, ordered):
    kit.check_toolchain(kit.run(kit.ROOT, "lean", "--version"), kit.run(kit.ROOT, "lake", "--version"))
    expected = b"".join(line for line in b"".join(ordered).splitlines(keepends=True)
                        if line.startswith(("'" + MODULE + ".").encode()))
    ideal = "".join(f"'{MODULE}.{name}' does not depend on any axioms\n" for name in names).encode()
    kit.check(expected == ideal, "historical axiom report changed")
    probes = "".join(f"#print axioms {MODULE}.{name}\n" for name in names).encode()
    seconds = {"original": [], "candidate": []}
    pairs = []
    with tempfile.TemporaryDirectory(prefix="sampling51-") as tmp:
        work = Path(tmp).resolve()
        kit.check(not work.is_relative_to(kit.ROOT), "use a temporary directory outside the clone")
        files = {}
        for role, data in (("original", original), ("candidate", candidate)):
            path = work / role / "SamplingArithmetic.lean"
            path.parent.mkdir()
            path.write_bytes(data + b"\n" + probes)
            files[role] = path
        for first, second in [("original", "candidate"), ("candidate", "original")] * 2:
            pair = {}
            for role in (first, second):
                path = files[role]
                start = perf_counter_ns()
                output = kit.run(kit.ROOT, "lake", "env", "lean", "--root=" + str(path.parent),
                                 "-DwarningAsError=true", str(path))
                elapsed = (perf_counter_ns() - start) / 1e9
                kit.check(output == ideal, "unexpected native output for " + role + ": " +
                          output.decode(errors="replace")[-2000:])
                seconds[role].append(elapsed)
                pair[role] = elapsed
            pairs.append({"first": first, "seconds": pair})
    medians = {k: median(v) for k, v in seconds.items()}
    return {"pairs": pairs, "median_seconds": medians, "empty_axiom_reports_per_run": len(names),
            "report_sha256": kit.sha(ideal),
            "median_elapsed_reduction": 1 - medians["candidate"] / medians["original"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--lean", action="store_true", help="run four alternating pairs after lake build FFBBP")
    modes.add_argument("--source", action="store_true", help="print the isolated candidate to standard output")
    args = parser.parse_args()
    _, _, trees, ordered, _ = kit.inputs()
    original = trees["strict"][SOURCE]
    candidate, names = generate(original)
    if args.source:
        sys.stdout.buffer.write(candidate)
        return
    summary = {"baseline": kit.STRICT, "module": MODULE, "original_sha256": PIN,
               "candidate_sha256": kit.sha(candidate), "original_bytes": len(original),
               "candidate_bytes": len(candidate), "source_reduction": 1 - len(candidate) / len(original),
               "unchanged_public_statements": names, "replaced_bodies": sorted(BODIES),
               "native": None, "admitted": False}
    if args.lean:
        summary["native"] = benchmark(original, candidate, names, ordered)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as err:
        sys.exit(f"Sampling proof comparison failed: {err}")
