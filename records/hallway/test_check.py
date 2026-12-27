"""Corrupt disposable observations to exercise the independent hallway checker."""
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from .check import AIR, ARCHIVE, CASES, STONE, geometry, judge, read


def example():
    with ZipFile(ARCHIVE) as bundle:
        return (json.loads(bundle.read("vanilla/base@r0.json")),
                json.loads(bundle.read("fixtures/base@r0.json")), CASES[0])


class HallwayTests(unittest.TestCase):
    def test_geometry(self):
        for turn in ("r0", "r180", "mr90", "r270"):
            cells = geometry(turn)
            self.assertEqual([len(c) for c in cells], [4, 8, 188, 376])
            self.assertEqual(len(set.union(*cells)), 576)

    def test_timing(self):
        row = judge(*example())
        self.assertEqual(dict(aperture_origin=[0, 100, 0], **row), read(Path(__file__).with_name("results.json"))["base"])
        close, opening = row["history"][:2]
        self.assertEqual((close["instant"], close["first_three"]), ("....", ["mmmm", "mmmm", "####"]))
        self.assertEqual((opening["instant"], opening["reach"], opening["last_change"]), ("####", 1, 3))
        self.assertEqual([h["reach"] for h in row["history"]], [3, 1]*8)

    def test_intermediate_faults(self):
        for pos, expected in [([23, 23, 0], "passage"), ([22, 23, 0], "wall"),
                              ([23, 22, 24], "floor"), ([26, 21, 24], "outside")]:
            with self.subTest(expected):
                trace, f, key = example()
                trace["entries"].insert(0, dict(kind="set", phase="input", tick=21,
                                                pos=pos, state=AIR if expected in ("wall", "floor") else STONE))
                with self.assertRaisesRegex(ValueError, expected):
                    judge(trace, f, key)

    def test_schedule_and_observation_coverage(self):
        trace, f, key = example()
        f["stimuli"][-1]["tick"] += 1
        with self.assertRaisesRegex(ValueError, "schedule"):
            judge(trace, f, key)
        f["stimuli"][-1]["tick"] -= 1
        trace["entities"].append(dict(tick=10, type="minecraft:item"))
        with self.assertRaisesRegex(ValueError, "entity or drop"):
            judge(trace, f, key)
        del trace["entities"]
        with self.assertRaisesRegex(ValueError, "untested"):
            judge(trace, f, key)
