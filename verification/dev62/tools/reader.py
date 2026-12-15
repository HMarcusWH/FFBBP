"""Run the trusted examples printed in this checkout, on fresh installations.

The clone URL resolves to the local Git checkout, including a detached PR merge.
Package acquisition uses the configured package index. Only the last install is offline.
"""
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
ORIGIN = "https://github.com/HMarcusWH/FFBBP.git"


def blocks(page, language, count):
    text = (ROOT / page).read_text(encoding="utf-8")
    entries = re.findall(r"^```" + language + r"\n(.*?)^```$", text, re.M | re.S)
    if len(entries) != count:
        raise ValueError(f"{page} expected {count} {language} blocks, found {len(entries)}")
    return entries


def run(label, cwd, script, env, *, command=("bash", "--noprofile", "--norc", "-eu", "-o", "pipefail")):
    print(f"Running {label}", flush=True)
    job = subprocess.run(command, cwd=cwd, env=env, input=script, text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if job.returncode:
        print(job.stdout, file=sys.stderr)
        job.check_returncode()
    return job.stdout.rstrip()


def check(tmp):
    clone, install, doctor, download, cold = blocks("docs/INSTALL.md", "bash", 5)
    readme, = blocks("README.md", "bash", 1)
    experiment, inspect = blocks("docs/QUICKSTART.md", "bash", 2)
    expected, = blocks("docs/QUICKSTART.md", "text", 1)
    tail, revision = blocks("docs/API.md", "python", 2)
    env = dict(os.environ, TMPDIR=str(tmp), PIP_DISABLE_PIP_VERSION_CHECK="1")
    for name in ("FFBBP_DEV61_SOURCE", "PYTHONPATH", "PYTHONHOME", "BASH_ENV"):
        env.pop(name, None)
    if clone.splitlines()[0] != f"git clone {ORIGIN}":
        raise ValueError("Check the public clone address in INSTALL.md")
    local = dict(env, GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0=f"url.{ROOT}.insteadOf",
                 GIT_CONFIG_VALUE_0=ORIGIN)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if run("clone", tmp, clone, local).splitlines()[-1] != head:
        raise ValueError("The clone must select the revision under test")
    checkout = tmp / "FFBBP"

    with TemporaryDirectory(dir=tmp) as trial:
        output = run("README", checkout, readme, dict(env, TMPDIR=trial))
    if output.splitlines()[-1] != "26 0.389189":
        raise ValueError(f"Unexpected README output\n{output}")
    online = install + doctor + download + 'printf "%s\\n" "$VIRTUAL_ENV" "$pack"\n'
    with TemporaryDirectory(dir=tmp) as trial:
        working = dict(env, TMPDIR=trial)
        output = run("install, doctor and wheel collection", checkout, online, working)
        venv, pack = map(Path, output.splitlines()[-2:])
        if "Ran 6 tests in" not in output or "LOCAL_RESEARCH" not in output:
            raise ValueError(f"Missing installed exercises or doctor report\n{output}")
        active = dict(working, PATH=f"{venv / 'bin'}:{env['PATH']}", VIRTUAL_ENV=str(venv))
        actual = run("quickstart", checkout, experiment + inspect, active)
        if not actual.endswith(expected.rstrip()):
            raise ValueError(f"Quickstart differs from its printed answer\n{actual}")
        manual = blocks("USER_MANUAL.md", "bash", 11)
        exercises = 'work=$(mktemp -d)\n' + "\n".join(manual[1:])
        transcript = run("manual, paper and guide walkthrough", checkout, exercises, active)
        saved = (checkout / "docs/manual/guide_walkthrough.txt").read_text(encoding="utf-8")
        if not transcript.endswith(saved.rstrip()):
            raise ValueError(f"Manual walkthrough differs from the reference\n{transcript}")
        run("installed command table", checkout, "python -I -B docs/manual/check_commands.py", active)
        run("corrected source rebuild", checkout,
            'python -I -B release/current/build.py --out "$TMPDIR/candidate"', active)
        python = ("python", "-I", "-B", "-")
        if run("count", trial, tail, active, command=python) != "5e-33":
            raise ValueError("Unexpected count tail")
        result = run("revision", trial, revision, active, command=python)
        size, rows, histories, tv = result.split()
        if ((size, rows, histories) != ("10000", "26800", "3")
                or abs(float(Fraction(tv)) - 0.25116831367287473) > 1e-12):
            raise ValueError(f"Unexpected revision result\n{result}")
        if pack.parent != Path(trial) or pack.is_symlink():
            raise ValueError("Expected a fresh local bundle")
        pack = pack.rename(tmp / "offline")
    if "--no-index" not in cold:
        raise ValueError("Offline installation must explicitly disable the index")
    output = run("index-free install", pack, cold, dict(env, PIP_NO_INDEX="1"))
    if "Ran 6 tests in" not in output:
        raise ValueError(f"Missing offline exercises\n{output}")
    print(f"Reader examples passed at {head}")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="FFBBP reader ") as folder:
        check(Path(folder).resolve())
