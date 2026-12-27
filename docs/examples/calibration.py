"""Score the two bundled short calibration sequences using the installed CLI."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sysconfig
from tempfile import TemporaryDirectory

EXAMPLES = Path(__file__).resolve().parents[2] / "runtime/source/examples"
# These are time splits for the fixed examples. Never infer a split from the scores.
CASES = (
    ("e7-s3-calibration-compare", "e7_s3_calibration", 3, 2),
    ("e7-s4-drifting-calibration-compare", "e7_s4_drifting_calibration", 6, 4),
)


def run(out):
    executable = Path(sysconfig.get_path("scripts")) / "ffbbp"
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    for command, folder, count, start in CASES:
        source = EXAMPLES / folder / "observations.json"
        observations = json.loads(source.read_bytes())
        if [row["epoch"] for row in observations] != list(range(count)):
            raise ValueError(f"{folder} has changed. Review the time split.")
        label = folder.split("_")[1]
        dest = out / f"{label}.json"
        subprocess.run(
            [executable, command, "--observations-json", source, "--holdout-start",
             str(start), "--out", dest],
            check=True, cwd=out, stdout=subprocess.PIPE, timeout=90,
        )
        result = json.loads(dest.read_bytes())
        score = result["heldout_mixture_log_score"]
        if result["holdout_start"] != start or not math.isfinite(score):
            raise ValueError(f"Invalid holdout result for {folder}")
        print(f"{label.upper()}  prefix={start}  held_out={count-start}  log_score={score:.6f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="new directory in which to keep the reports")
    args = parser.parse_args()
    if args.out:
        run(args.out)
    else:
        with TemporaryDirectory() as work:
            run(Path(work) / "scores")
