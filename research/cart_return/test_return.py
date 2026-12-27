"""Regression and checker sensitivity tests without a Rust build or Java."""
from copy import deepcopy
import json
import unittest
from zipfile import ZipFile

import study as s


def load(f, backend="vanilla"):
    folder = "uphill" if f["name"].startswith("uphill") else "variant2"
    with ZipFile(s.HERE/"evidence.zip") as z:
        return json.loads(z.read(f"{folder}/{backend}/{f['id']}.json"))


class ReturnTests(unittest.TestCase):
    def setUp(self):
        self.f = s.variant("impulse", 0, 0, 23)
        self.t = load(self.f)

    def score(self, t):
        return s.check(t, self.f, "impulse", 0)

    def test_conditioned_reset(self):
        score = self.score(self.t)
        self.assertTrue(score["reusable"])
        self.assertFalse(score["exact_seed_reset"])
        self.assertEqual(len(score["stops"]), 6)
        self.assertEqual(score["blocks"], 7)
        self.assertEqual(score["stops"][0], [1.5100000095367427, 2, .5, 0, 0, 0])
        self.assertEqual(score["restored"], [55+23*i for i in range(6)])

    def test_drift_and_replacement(self):
        for field in ("id", "motion", "pos"):
            t = deepcopy(self.t)
            last = t["entities"][-1]
            if field == "id":
                last[field] += 1
            else:
                last[field][0] += 1e-8
            self.assertFalse(self.score(t)["reusable"], field)

    def test_load_input_and_detector(self):
        t = deepcopy(self.t)
        t["signal"][32] = 0
        self.assertFalse(self.score(t)["reusable"])
        for tick, pos in ((33, [0, 1, 0]), (36, [0, 3, 0]), (55, [1, 3, 0])):
            t = deepcopy(self.t)
            for e in t["entries"]:
                if e["kind"] == "set" and e["pos"] == pos and e["tick"] == tick:
                    e["state"] = s.AIR
            self.assertFalse(self.score(t)["reusable"])

    def test_negative_controls(self):
        for mode, delay in (("absent", 38), ("early", 19), ("double", 38)):
            f = s.variant(mode, 3, 1, delay)
            score = s.check(load(f), f, mode, 3)
            self.assertTrue(score["valid"])
            self.assertFalse(score["reusable"])
            self.assertEqual(len(score["strokes"]), {"absent": 0, "early": 2, "double": 1}[mode])

    def test_slope_counterexample_and_clearance(self):
        f = s.build("return", 0, 0, 15)
        j, r = load(f), load(f, "engine")
        self.assertFalse(s.check(j, f, "return", 0)["reusable"])
        self.assertTrue(s.check(r, f, "return", 0)["reusable"])
        _, actual, predicted = s.probe.difference(*[s.probe.normalized(t["entities"]) for t in (j, r)])
        self.assertEqual(actual["tick"], 35)
        self.assertEqual(actual["motion"], [0, 0, 0])
        self.assertLess(predicted["motion"][0], 0)
        self.assertEqual(s.probe.difference(j["entries"], r["entries"])[1]["tick"], 53)
        g = s.variant("clear", 0, 0, 15)
        for origin in ("vanilla", "engine"):
            self.assertTrue(s.check(load(g, origin), g, "clear", 0)["reusable"])


if __name__ == "__main__":
    unittest.main()
