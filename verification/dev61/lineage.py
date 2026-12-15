"""Verify the dated DEV59 assessment and identify both DEV61 workflow edits."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "475a120e0609b611e92270bda625ea375f036099"
RECORD = "verification/register/DEV59_PROGRAMME_ASSESSMENT.json"
CHECKER = "verification/diagnostics/dev59_programme.py"
WORKFLOWS = {
    ".github/workflows/host.yml": (
        "(github.event_name == 'pull_request' && startsWith(github.head_ref, 'feat/dev59-'))",
        "github.event_name == 'pull_request'"),
    ".github/workflows/engineering.yml": (CHECKER, "verification/dev61/lineage.py"),
}


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=ROOT)


def validate_workflow(path, before, after):
    old, new = (v.encode() for v in WORKFLOWS[path])
    if before.count(old) != 1 or after != before.replace(old, new):
        raise ValueError(f"Unreviewed workflow change in {path}")


def main():
    # The earlier assessment pins its own CI files. Check it in the actual
    # parent tree, then reproduce the live assessment allowing ONLY those edits.
    if git("rev-parse", BASE + "^{tree}").strip() != b"950de317f1d70c206e29fa095cd243f8cff5796c":
        raise ValueError("DEV60 tree identity changed")
    with tempfile.TemporaryDirectory() as work:
        prior = Path(work) / "parent"
        git("worktree", "add", "--detach", "--quiet", str(prior), BASE)
        try:
            subprocess.run([sys.executable, "-I", "-B", CHECKER], cwd=prior, check=True)
            saved = (prior / RECORD).read_bytes()
            if saved != (ROOT / RECORD).read_bytes():
                raise ValueError("Dated programme was overwritten")
            expected = json.loads(saved)
            changed = {}
            for name in WORKFLOWS:
                path = ROOT / name
                if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
                    raise ValueError("Redirected workflow")
                old, new = (prior / name).read_bytes(), path.read_bytes()
                validate_workflow(name, old, new)
                changed[name] = sha256(new).hexdigest()
                entries = [p["input_sha256"] for p in expected["packages"] if name in p["input_sha256"]]
                if len(entries) != 1 or entries[0][name] != sha256(old).hexdigest():
                    raise ValueError("Dated workflow binding differs")
                entries[0][name] = changed[name]
        finally:
            git("worktree", "remove", "--force", str(prior))
    sys.path.insert(0, str(ROOT / "verification/diagnostics"))
    import dev59_programme as old
    if old.assessment() != expected or old.DOCUMENT.read_bytes() != old.markdown(expected):
        raise ValueError("Live programme differs outside the reviewed workflow bindings")
    print(json.dumps({"parent": BASE, "current_workflow_sha256": changed,
                      "independent_acceptances": 0, "release_authorized": False}, sort_keys=True))


if __name__ == "__main__":
    main()
