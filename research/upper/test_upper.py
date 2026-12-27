"""Regress the physical upper signal and its timing controls."""

import tempfile
import unittest
from pathlib import Path

import upper as u


class Upper(unittest.TestCase):
    def test_physical_ports(self):
        d = u.design()
        self.assertEqual(len(d["ports"]), 5)
        self.assertEqual(
            {f"{x},{y}" for (x, y), _, _ in d["ports"]}, set(d["levers"])
        )
        self.assertNotIn("2,8", d["levers"])
        self.assertIn([5, 7, "minecraft:observer[facing=down,powered=false]"], d["states"][0])
        for step in d["steps"]:
            for (x, y), _ in step:
                self.assertIn(f"{x},{y}", d["levers"])

    def test_timing_and_replay(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "out"
            u.run(root)
            self.assertEqual(
                (root / "report.json").read_bytes(), (u.HERE / "report.json").read_bytes()
            )
            r = u.v.c.read(root / "report.json")
            self.assertEqual(r["counts"]["control"], {"open": 1})
            self.assertIn(u.OPEN, r["winners"]["opening"])
            self.assertIn(u.CLOSE, r["winners"]["closing"])
            self.assertEqual(r["winners"]["delays"], ["(1, 1)"])
            for row in r["traces"].values():
                self.assertEqual(row["uses"], 120)
                self.assertEqual(row["stages"], 6)
                self.assertEqual(len(row["opens"]), 3)
                pulses = row["first_cycle_rises"]
                self.assertEqual(len(pulses), 12)
                for i in range(0, 12, 3):
                    t = pulses[i][0]
                    self.assertEqual(
                        pulses[i:i + 3], [[t, 5, 7], [t + 2, 4, 8], [t + 4, 3, 8]]
                    )

    def test_missing_edge(self):
        d = u.design()
        d["steps"][3].pop()
        self.assertNotEqual(u.batch([d])[0]["status"], "matched")
