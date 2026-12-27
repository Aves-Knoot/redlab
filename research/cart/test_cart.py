"""Offline controls for the isolated minecart detector study."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import probe


ARCHIVE = probe.HERE / "evidence.zip"


def observation(mode, phase):
    with ZipFile(ARCHIVE) as z:
        return json.loads(z.read(f"vanilla/cart_{mode}_{phase:02}@r0.json"))


class Relay(unittest.TestCase):
    def test_all_phase_windows(self):
        with TemporaryDirectory() as tmp, ZipFile(ARCHIVE) as z:
            run = Path(tmp)
            probe.prepare(run)
            probe.restore(run, ARCHIVE)
            (run / "engine").mkdir()
            for path in (run / "fixtures").glob("*.json"):
                (run / "engine" / path.name).write_bytes(z.read("engine/" + path.name))
            result = probe.analyze(run)
            self.assertTrue(result["passed"])
            self.assertFalse(result["eligible_for_door"])
            self.assertEqual(json.loads(z.read("results.json")), result)
            self.assertEqual(result["summary"]["removed"]["release_delays"],
                             [0, *range(19, -1, -1)])
            self.assertEqual(result["summary"]["held"]["automatic_returns"], 0)

    def test_wrong_phase(self):
        trace = observation("held", 13)
        event = next(e for e in trace["entries"] if e["kind"] == "set" and e["pos"] == probe.RAIL)
        event["phase"] = "entities"
        self.assertFalse(probe.score(trace, "held", 13)["passed"])

    def test_phantom_rail_signal(self):
        trace = observation("empty", 0)
        trace["signal"][4] = 15
        self.assertFalse(probe.score(trace, "empty", 0)["passed"])

    def test_swapped_cart(self):
        trace = observation("held", 20)
        trace["entities"][-1]["id"] += 1
        self.assertFalse(probe.score(trace, "held", 20)["passed"])

    def test_drift(self):
        trace = observation("held", 1)
        trace["entities"][-1]["pos"][0] += 1e-6
        self.assertFalse(probe.score(trace, "held", 1)["passed"])


if __name__ == "__main__":
    unittest.main()
