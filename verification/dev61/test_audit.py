"""Regression checks for the DEV61 decision and dependency audit."""
from graphlib import CycleError
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit


class Programme(unittest.TestCase):
    def setUp(self):
        self.plan = audit.programme.read(audit.programme.LAW)
        self.tasks = {r["id"]: r for r in self.plan["tasks"]}

    def test_graph(self):
        dag = audit.graph(self.plan)
        self.assertEqual((dag["original_edges"], dag["combined_edges"]), (151, 266))
        self.assertEqual(dag["unblocked_by_dependencies"], ["B001"])
        self.assertEqual(dag["topological_order"][-1], "B068")

    def test_additional_cycle(self):
        self.tasks["B001"]["additional_dependencies"] = ["F001"]
        with self.assertRaises(CycleError):
            audit.graph(self.plan)

    def test_unknown_predecessor(self):
        self.tasks["B002"]["original_dependencies"] = ["B000"]
        with self.assertRaisesRegex(ValueError, "dependencies"):
            audit.graph(self.plan)

    def test_subtask_alias(self):
        self.tasks["F003"]["subtasks"][1]["id"] = "F003.1"
        with self.assertRaisesRegex(ValueError, "subtasks"):
            audit.graph(self.plan)

    def test_no_promotions(self):
        self.tasks["F005"]["independent_acceptance"] = True
        with self.assertRaisesRegex(ValueError, "decision"):
            audit.graph(self.plan)

    def test_mapped_and_unmapped_are_both_open(self):
        report = audit.render()
        summary = report["summary"]
        self.assertEqual(summary["requirements"], summary["open"])
        self.assertEqual(summary["subtasks"], 370)
        self.assertEqual(summary["independent_acceptances"], 0)
        self.assertFalse(summary["release_authorized"])
        self.assertLess(summary["with_dev60_or_dev61_links"], 74)
        self.assertEqual(summary["references"]["checkout"], {"match": 202, "changed": 23, "absent": 33})


if __name__ == "__main__":
    unittest.main()
