"""Offline hallway acceptance checks. Uses neither a JVM nor a Rust build."""
import json
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import three_hall as h

ARCHIVE = h.ROOT / "evidence/three-hall.zip"
CAP_ARCHIVE = h.ROOT / "evidence/three-cap.zip"


def core_writes(trace, delay):
    """Align each half-cycle on the electrical input, retaining order within ticks."""
    flips = trace["probe"]["flips"]
    edge = 0
    for e in trace["entries"]:
        if e["kind"] != "set" or e["pos"][2] or e["pos"][1] >= 8:
            continue
        while edge+1 < len(flips) and e["tick"] >= flips[edge+1]:
            edge += 1
        yield edge, e["tick"] - flips[edge] - delay, e["pos"], e["state"]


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

    def test_upper_input(self):
        with ZipFile(ARCHIVE) as original, ZipFile(CAP_ARCHIVE) as revised:
            reference = json.loads(original.read("representatives.json"))
            mapping = json.loads(revised.read("representatives.json"))
            report = json.loads(revised.read("results.json"))
            h.regression(report, 32)
            names = {f"{v}56_{i:02}@r0" for v in h.CAP_VARIANTS for i in range(32)}
            self.assertEqual(set(report["results"]), names)
            self.assertEqual(set(mapping), names)

            @lru_cache(maxsize=None)
            def writes(archive, key, delay):
                trace = json.loads(archive.read("vanilla/"+key+".json"))
                return list(core_writes(trace, delay))

            for key in sorted(names):
                row = report["results"][key]
                direct = key.replace("caprep", "cap").replace("quartzcap", "quartz").replace("cap", "hall")
                delay = int("rep" in key)
                with self.subTest(key=key):
                    self.assertEqual(row["setup"]["upper_pistons"],
                                     [[2,7,0,4096], [3,7,0,514], [4,7,0,2048]])
                    self.assertEqual(row["java"]["counted_baseline"], [7,9,1])
                    self.assertEqual(row["java"]["device_included"], [7,9,2])
                    self.assertEqual(row["java"]["input_rig_included"], [7,9,2+delay])
                    self.assertEqual([e["from_output"] for e in row["java"]["edges"]], [36,19]*3)
                    before = writes(original, reference[direct], 0)
                    self.assertEqual(len(before), 966)
                    self.assertEqual(writes(revised, mapping[key], delay), before)


if __name__ == "__main__":
    unittest.main()
