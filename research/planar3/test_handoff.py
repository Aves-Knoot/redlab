import json
import unittest
from pathlib import Path
import search

HERE = Path(__file__).resolve().parent


class Handoff(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((HERE / "drive.json").read_bytes())
        self.report = json.loads((HERE / "report.json").read_bytes())

    def test_inside(self):
        d = self.d
        rebuilt = search.witness()
        for key, mount in d["levers"].items():
            if key != "6,4":
                rebuilt = search.convert(rebuilt, key, mount)
        self.assertEqual(rebuilt, d)
        self.assertEqual(len(d["ports"]), 10)
        self.assertEqual(len(d["levers"]), 6)
        self.assertEqual(d["bounds"], [7, 7])
        self.assertEqual(
            search.batch([d]), [dict(checked=48, completed=54, status="matched")]
        )
        opened = {(x, y): v for x, y, v in d["states"][13]}
        for x in range(2, 5):
            for y in range(2, 5):
                self.assertNotIn((x, y), opened)
            for q in ((1, x), (5, x), (x, 1), (x, 5)):
                self.assertEqual(opened[q], "minecraft:stone")

    def test_timing_and_bounds(self):
        d = self.d
        transient, escaped, bad_timing = search.batch(
            [
                dict(d, checkpoints=None),
                dict(d, bounds=[6, 7]),
                search.trial(0, 3, 2, 5, False),
            ]
        )
        self.assertEqual(transient["stage"], 5)
        self.assertIn("moving_piston", str(transient["diff"]))
        self.assertEqual(escaped["reason"], "motion outside bounds")
        self.assertEqual(bad_timing["stage"], 13)

    def test_required(self):
        self.assertEqual(len(self.report["omissions"]), 4)
        for p, r in self.report["omissions"]:
            self.assertEqual(r["status"], "mismatch")
            steps = [[op for op in step if op[0] != p] for step in self.d["steps"]]
            self.assertEqual(search.batch([dict(self.d, steps=steps)]), [r])
