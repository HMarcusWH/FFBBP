"""Run the OWN_DATA.md tutorial and check the installed finite group filter.

From the repository root, use python -I -B docs/examples/check_inputs.py -v.
The first test executes the three reviewed Bash blocks outside the checkout.
"""
from dataclasses import replace
import json
import math
import os
from pathlib import Path
import re
import runpy
import subprocess
import sysconfig
import tempfile
import unittest

from ffbbp.common import Refusal, digest
from ffbbp.multisensor_group import (
    ExactGroupFieldFilter, FiniteGroupFieldModel, ObservationOpportunity,
    PhysicalEpoch, demo_model,
)


HERE = Path(__file__).resolve().parent
check_installation = runpy.run_path(str(HERE / "verify.py"))["check_installation"]


def observe(source, event, status, marks, revision=0):
    record = dict(camera=source, event=event, status=status, marks=marks)
    return ObservationOpportunity(source, event, status, marks,
                                  revision=revision, source_sha256=digest(record))


def epochs():
    return [
        PhysicalEpoch(i, float(i), (
            observe("camera_a", f"A{i}", "ACTIVE", [i]),
            observe("camera_b", f"B{i}", "ACTIVE", [1 - i]),
        )) for i in range(2)
    ]


def inputs(path):
    return [PhysicalEpoch.from_dict(row) for row in json.loads(path.read_bytes())]


class Inputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        check_installation()

    @classmethod
    def tearDownClass(cls):
        check_installation()

    def test_tutorial(self):
        article = (HERE.parent / "OWN_DATA.md").read_text(encoding="utf-8")
        blocks = re.findall(r"^```bash\n(.*?)^```$", article, re.M | re.S)
        self.assertEqual(len(blocks), 3)
        with tempfile.TemporaryDirectory(prefix="input tutorial ") as root:
            env = {
                "HOME": root, "TMPDIR": root, "LC_ALL": "C.UTF-8",
                "PATH": sysconfig.get_path("scripts") + os.pathsep + os.defpath,
                "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
                "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1",
            }
            script = "\n".join(blocks) + '\nprintf "%s\\n" "$lab"\n'
            proc = subprocess.run(
                ["bash", "--noprofile", "--norc", "-euo", "pipefail"],
                cwd=root, env=env, input=script, text=True, capture_output=True, timeout=120,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            start, *observations, replay, values, location = proc.stdout.splitlines()
            self.assertEqual(json.loads(start)["claim"], "SOFT_ONLY")
            self.assertEqual(json.loads(replay)["claim"], "SOFT_ONLY")
            self.assertEqual(observations, [
                "return 26 2 0.485326 0.188884",
                "empty 26 2 0.290546 0.112353",
                "off 26 1 0.542466 0.207987",
                "unknown UNKNOWN availability cannot become inactive or observed-empty",
            ])
            self.assertEqual(values, "0.290546 0.112353")
            # Verify the published table and the sample source, not just the code.
            for line in observations[:3]:
                name, states, active, both, joint = line.split()
                row, = [r for r in article.splitlines() if r.startswith(f"| `{name}`")]
                self.assertEqual([x.strip() for x in row.split("|")[2:-1]],
                                 [states, active, both, joint])
            sample, = re.findall(r"^```json\n(.*?)^```$", article, re.M | re.S)
            self.assertEqual(digest(json.loads(sample)),
                             observe("camera_b", "B1", "ACTIVE", []).source_sha256)
            lab = Path(location)
            self.assertEqual(lab.parent.resolve(), Path(root).resolve())
            self.assertFalse((lab / "unknown.json").exists())
            model = FiniteGroupFieldModel.from_dict(json.loads((lab / "base/model.json").read_bytes()))
            for name, status, marks in [
                ("return", "ACTIVE", [0]), ("empty", "ACTIVE", []), ("off", "INACTIVE", []),
            ]:
                with self.subTest(case=name):
                    data = inputs(lab / f"{name}.json")
                    first, last = inputs(lab / "base/epochs.json")
                    new = observe("camera_b", "B1", status, marks)
                    self.assertEqual(data, [
                        first, replace(last, opportunities=(last.opportunities[0], new)),
                    ])
                    left, right = ExactGroupFieldFilter(model), ExactGroupFieldFilter(model)
                    a = left.run(data, algorithm="A")
                    b = right.run(data, algorithm="B")
                    for result in (a, b):
                        self.assertEqual(result["posterior_states"], 26)
                        self.assertEqual(result["sensor_opportunities"], 4)
                        self.assertEqual(result["trace"][-1]["active_factors"], 1 if name == "off" else 2)
                        pair, = result["pairwise_group"]
                        self.assertAlmostEqual(pair["p_cogroup_given_both_exist"],
                                               pair["p_exist_and_cogroup"] / pair["p_both_exist"],
                                               delta=1e-12)
                    for engine in (left, right):
                        rows = engine.posterior_as_rows()
                        self.assertEqual(len(rows), 26)
                        self.assertAlmostEqual(math.fsum(row["probability"] for row in rows),
                                               1.0, delta=1e-12)
                    for x, y in zip(left.posterior_as_rows(), right.posterior_as_rows(), strict=True):
                        self.assertAlmostEqual(x.pop("probability"), y.pop("probability"), delta=1e-12)
                        self.assertEqual(x, y)
                    if name == "empty":
                        self.assertEqual(b, json.loads((lab / "replay/posterior.json").read_bytes()))
                        self.assertEqual(json.loads((lab / "replay/run.json").read_bytes())["algorithm"], "B")

    def test_refusals(self):
        first, last = epochs()
        a, b = last.opportunities
        with self.assertRaisesRegex(Refusal, "multiple exposures"):
            replace(last, opportunities=(a, a))
        with self.assertRaisesRegex(Refusal, "unsupported opportunity fields"):
            ObservationOpportunity.from_dict({"extra": 1})
        with self.assertRaisesRegex(Refusal, "time uncertainty"):
            replace(b, clock_uncertainty=1)
        engine = ExactGroupFieldFilter(demo_model())
        engine.update(first)
        previous = engine.result()
        for bad, reason in [
            ((a,), "all configured sensors"),
            ((a, observe("camera_b", "B1", "UNKNOWN", [])), "UNKNOWN availability"),
        ]:
            with self.assertRaisesRegex(Refusal, reason):
                engine.update(replace(last, opportunities=bad))
            self.assertEqual(engine.result(), previous)

    def test_undefined_conditioning(self):
        # The second entity can never be born. Clutter still explains returns.
        model = replace(demo_model(), model_id="one-possible-birth", birth_probability=(0.75, 0.0))
        pair, = ExactGroupFieldFilter(model).run(epochs())["pairwise_group"]
        self.assertEqual(pair["p_both_exist"], 0.0)
        self.assertEqual(pair["p_exist_and_cogroup"], 0.0)
        self.assertIsNone(pair["p_cogroup_given_both_exist"])

    def test_correction(self):
        engine = ExactGroupFieldFilter(demo_model())
        first, last = epochs()
        original = engine.run([first, last])
        op = observe("camera_b", "B1", "ACTIVE", [], revision=1)
        correction = dict(source_id=op.source_id, event_id=op.event_id, replacement=op)
        self.assertTrue(engine.correct(**correction))
        self.assertFalse(engine.correct(**correction))
        revised = engine.result()
        self.assertEqual(revised["generation"], 1)
        self.assertEqual(len(revised["revision_history"]), 1)
        self.assertNotEqual(original["pairwise_group"], revised["pairwise_group"])
        fresh = ExactGroupFieldFilter(demo_model())
        fresh.run([first, replace(last, opportunities=(last.opportunities[0], op))])
        self.assertEqual(engine.posterior_as_rows(), fresh.posterior_as_rows())


if __name__ == "__main__":
    unittest.main()
