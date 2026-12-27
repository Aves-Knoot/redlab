"""Rebuild both experiments and preserve failures of the timing controls."""

import tempfile
import unittest
from pathlib import Path

import sweep
import through as v


class Through(unittest.TestCase):
    def test_assembly(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            v.run(root)
            self.assertEqual((root / "report.json").read_bytes(),
                             (v.HERE / "report.json").read_bytes())
            for f, frames in v.cases():
                full = f["size"][0] == 2
                switches = {tuple(e["pos"]) for e in f["stimuli"]}
                self.assertEqual(len(switches), 8 + full)
                self.assertEqual(len(f["blocks"]), 34 + 8 * full)
                self.assertEqual(len(f["stimuli"]), 3 * (54 + 4 * full))
                self.assertEqual(len(frames), 9)
                if not full:
                    self.assertTrue(all(x == 0 for x, y, z, b in f["blocks"]))
                    self.assertTrue(all(x == 0 for x, y, z in switches))
            tr = v.verify.c.read(root / "engine" / (f["id"] + ".json"))
            f["stimuli"].pop()
            with self.assertRaisesRegex(ValueError, "uses"):
                v.score(f, frames, tr)
            tr["entries"].insert(0, dict(kind="set", tick=1,
                                       pos=[2, 2, 1], state="minecraft:stone"))
            with self.assertRaisesRegex(ValueError, "escape"):
                v.score(f, frames, tr)

    def test_controls(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "controls"
            sweep.run(root)
            self.assertEqual((root / "sweep.json").read_bytes(),
                             (v.HERE / "sweep.json").read_bytes())
            results = v.verify.c.read(root / "sweep.json")
            self.assertEqual({k for k, s in results.items() if s == "matched"},
                             {f"timing_{i}_{j}_1" for i in range(3) for j in range(3, 6)})
            self.assertIn("stage 4 differs", results["east"])
            self.assertIn("stage 15 differs", results["bank_idle"])

    def test_monitor(self):
        source = v.observe()
        self.assertIn("origin.offset(width-1,y,z)", source)
        self.assertIn("origin.offset(width+1,10,7)", source)
        self.assertIn("origin.offset(width-4,3,1)", source)
