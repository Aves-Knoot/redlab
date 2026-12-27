"""Offline coverage for square apertures, construction, timing and negative controls."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import solid
import controls


class SmallDoorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as td:
            run = Path(td)
            cls.cases = solid.prepare(run / "fixtures")
            controls.restore(solid.ROOT / "evidence/solid.zip", run, cls.cases)
            controls.timed(run, run / "timed")
            cls.samples = {}
            for label in solid.ARCHIVES:
                key = f"ctrl{label}_00@r0"
                cls.samples[label] = (
                    controls.read(run / "vanilla" / (key + ".json")),
                    controls.read(run / "timed" / (key + ".json")),
                    cls.cases[key][2],
                )

    def test_aperture_and_reset(self):
        self.assertEqual(len(self.cases), 96)
        for label, (trace, fixture, ports) in self.samples.items():
            with self.subTest(label=label):
                door, rays, ring = controls.geometry(ports)
                self.assertEqual((len(door), len(door | rays), len(ring)), (4, 28, 8))
                metrics = controls.measure(trace, fixture, ports)
                self.assertTrue(
                    metrics["native_air_equivalent"] and metrics["exact_reset"]
                )
                self.assertEqual(
                    [edge["stable_gt"] for edge in metrics["edges"]], [1, 3] * 3
                )
                self.assertEqual(metrics["axial_frame_checks"], label == "floor")
                self.assertEqual(metrics["initial_unchanged"], label != "classic")
                self.assertEqual(metrics["volume"], 30 if label == "floor" else 24)

    def test_wrong_plane_or_wrong_power_is_rejected(self):
        trace, fixture, ports = self.samples["classic"]
        for changed in (
            dict(ports, door=[2, 0, 1]),
            dict(ports, expected_rest=fixture["blocks"]),
        ):
            self.assertFalse(controls.measure(trace, fixture, changed)["endpoints_ok"])

    def test_unobserved_cell_cannot_hide_a_blocked_approach(self):
        trace, fixture, ports = self.samples["floor"]
        cell = [2, 1, -3, "minecraft:stone"]
        rest = sorted(trace["initial"] + [cell])
        blocked = controls.measure(
            dict(trace, initial=rest), fixture, dict(ports, expected_rest=rest)
        )
        self.assertFalse(blocked["endpoints_ok"])
        self.assertFalse(blocked["native_air_equivalent"])


if __name__ == "__main__":
    unittest.main()
