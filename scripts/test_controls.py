"""Small offline regression checks against the archived 56 reference."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import controls


class ControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as tmp, ZipFile(controls.ROOT / "evidence/controls.zip") as src:
            run = Path(tmp)
            key = "ctrl56_00@r0"
            name = key + ".json"
            cases = controls.prepare(controls.ROOT / "records/redstonepedia", run / "fixtures", 1)
            _, _, cls.ports, cls.reported = cases[key]
            (run / "vanilla").mkdir()
            data = src.read("vanilla/" + name)
            (run / "vanilla" / name).write_bytes(data)
            cls.data = data
            controls.timed(run, run / "timed")
            cls.fixture = controls.read(run / "timed" / name)

    def setUp(self):
        self.trace = json.loads(self.data)

    def score(self):
        return controls.measure(self.trace, self.fixture, self.ports)

    def test_bounce_and_rest(self):
        metrics = self.score()
        self.assertTrue(metrics["exact_reset"] and metrics["axial_frame_checks"])
        self.assertFalse(metrics["no_open_bounce"])
        self.assertEqual(metrics["edges"][0]["changes"], [28, 31, 36])
        self.assertEqual(metrics["edges"][1]["stable_gt"], 19)
        self.assertEqual(metrics["with_lever"], [7, 9, 1])
        self.assertEqual(metrics["dimensions"], [7, 8, 1])

    def test_periodic_does_not_imply_exact_reset(self):
        self.trace["entries"].append(dict(kind="set", tick=self.trace["ticks"],
            phase="block_ticks", pos=[0, 0, 0], state="minecraft:stone"))
        metrics = self.score()
        self.assertTrue(metrics["periodic"] and metrics["endpoints_ok"])
        self.assertFalse(metrics["exact_reset"])

    def test_frame_and_opening_are_separate(self):
        self.trace["entries"].extend([
            dict(kind="set", tick=38, phase="block_ticks", pos=[1, 5, 0], state="minecraft:air"),
            dict(kind="set", tick=39, phase="input", pos=[1, 5, 0], state="minecraft:stone"),
        ])
        self.trace["entries"].sort(key=lambda e: e["tick"])
        metrics = self.score()
        self.assertTrue(metrics["exact_reset"])
        self.assertFalse(metrics["axial_frame_checks"])
        self.assertEqual(metrics["edges"][0]["frame"], 11)

    def test_order_and_power_cannot_pass_on_endpoints_alone(self):
        engine = json.loads(self.data)
        engine["powers"] = engine.pop("probe")["powers"]
        engine["powers"][1][0][3] ^= 1
        events = engine["entries"]
        k = next(i for i in range(len(events)-1)
                 if events[i]["kind"] == events[i+1]["kind"] == "neighbor" and events[i] != events[i+1])
        events[k], events[k+1] = events[k+1], events[k]
        result = controls.compare(self.fixture, self.ports, self.trace, engine, self.reported)
        self.assertTrue(result["engine"]["exact_reset"])
        self.assertFalse(result["match"])
        self.assertEqual(result["differences"]["entries"]["index"], k)
        self.assertEqual(result["differences"]["powers"]["index"], 1)


if __name__ == "__main__":
    unittest.main()
