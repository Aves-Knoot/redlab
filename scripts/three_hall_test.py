"""Offline hallway acceptance checks. Uses neither a JVM nor a Rust build."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import three_hall as h

ARCHIVE = h.ROOT / "evidence/three-hall.zip"


class HallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(ARCHIVE) as z:
            cls.report = json.loads(z.read("results.json"))
        cls.temp = TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.run_path = Path(cls.temp.name)
        cls.cases = h.prepare(cls.run_path, 1, h.VARIANTS)

    def case(self, name):
        key = name+"_00@r0"
        label, fixture, ports, _ = self.cases[key]
        primary = h.read(self.run_path / "base" / f"ctrl{label}_00@r0.json")
        with ZipFile(ARCHIVE) as z:
            rep = json.loads(z.read("representatives.json"))[key]
            trace = json.loads(z.read("vanilla/"+rep+".json"))
        trace.update(fixture=key, origin=fixture["origin"])
        self.assertEqual(h.sha256(h.c.compact(trace)).hexdigest(),
                         self.report["results"][key]["vanilla_sha256"])
        timed = dict(fixture, ticks=trace["ticks"],
                     stimuli=[dict(tick=t) for t in trace["probe"]["flips"]])
        return trace, timed, ports, primary

    def test_exact_coverage(self):
        names = {f"{v}{d}_{i:02}@r0" for v in h.VARIANTS for d in ("56", "63") for i in range(32)}
        self.assertEqual(set(self.report["results"]), names)
        h.regression(self.report, 32)
        self.assertEqual(sum(s["passes"] for s in self.report["summary"].values()), 192)
        self.assertEqual(sum(s["events"] for s in self.report["summary"].values()), 3494772)

    def test_initial_position(self):
        for name in self.report["summary"]:
            with self.subTest(name=name):
                args = self.case(name)
                measured = h.measure(*args)
                row = self.report["results"][name+"_00@r0"]
                self.assertEqual(measured, row["java"])
                self.assertEqual(measured["external_cells"], 72)
                if name.startswith("hall"):
                    self.assertFalse(any(row["air_comparison"].values()))
                if name.endswith("rep56"):
                    self.assertEqual(row["setup"]["closed"], 1)
                    self.assertEqual(len(row["setup_changes"]), 18)
                    self.assertTrue(measured["checks"]["reset"])
                    self.assertFalse(measured["checks"]["functional"])

    def test_transient_wall_displacement(self):
        trace, timed, ports, primary = self.case("hall63")
        trace["entries"][0:0] = [dict(kind="set", tick=1, pos=[1,3,-3], phase="input", state=state)
                                  for state in (h.c.AIR, h.WALL)]
        checks = h.measure(trace, timed, ports, primary)["checks"]
        self.assertFalse(checks["unmodified_wall"])
        self.assertTrue(checks["reset"])

    def test_repeater_clock(self):
        for name in ("rep63", "quartzrep63"):
            metrics = h.measure(*self.case(name))
            self.assertEqual({(e["from_use"], e["output_tick"], e["from_output"])
                              for e in metrics["edges"]}, {(16, 2, 15)})
            self.assertEqual(metrics["input_rig_included"], [8, 9, 3])


if __name__ == "__main__":
    unittest.main()
