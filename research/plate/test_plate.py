"""Offline plate fixture, checker and differential regression tests."""
from copy import deepcopy
import json
import unittest
from zipfile import ZipFile

import plate as p


def trial(mode="both", hold=23, rotation=0, location=0):
    f = p.build(mode, rotation, location, hold)
    with ZipFile(p.HERE/"evidence.zip") as z:
        name = f["id"]+".json"
        t = json.loads(z.read("vanilla/"+name))
    return f, t, mode, rotation, hold


class PlateTests(unittest.TestCase):
    def test_no_intervention(self):
        for args in p.cases():
            f = p.build(*args)
            self.assertFalse(any(s["action"] in ("set", "summon") for s in f["stimuli"]))
            live = [s for s in f["stimuli"] if s["tick"] >= p.FIRST]
            self.assertEqual(len(live), 2*p.CYCLES)
            self.assertTrue(all(s["action"] == "use" and s["pos"] == live[0]["pos"] for s in live))

    def test_timing_and_load(self):
        for hold, drop in ((17, 27), (23, 27), (37, 47)):
            k = p.score(*trial(hold=hold))
            self.assertTrue(k["accepted"])
            self.assertEqual(k["levels"][:3], [[64, "entities", 1], [74, "block_ticks", 2],
                                               [57+drop, "block_ticks", 0]])
            self.assertEqual(k["blocks_including_heads"], 10)
        k = p.score(*trial("load", rotation=2, location=1))
        self.assertTrue(k["accepted"])
        self.assertEqual(k["dust"][0][:3], [[64, 1], [74, 2], [84, 0]])
        self.assertEqual(k["dust"][1][:2], [[74, 1], [84, 0]])
        self.assertTrue(p.score(*trial("swap"))["accepted"])

    def test_expected_failures(self):
        for mode in ("straight", "one", "empty", "iron", "bare", "both"):
            k = p.score(*trial(mode, hold=15 if mode == "both" else 23))
            self.assertTrue(k["valid"], mode)
            self.assertFalse(k["accepted"], mode)
            self.assertEqual([v for _, _, v in k["levels"]],
                             [] if mode in ("straight", "empty") else [1, 0]*p.CYCLES)
            if mode == "bare":
                self.assertEqual(k["piston_events"][2][0], 65)
                self.assertFalse(any(k["landed"]))

    def test_observation_tampering(self):
        f, t, *args = trial()
        for problem in ("phase", "signal", "replacement", "drift", "grid", "input"):
            changed = deepcopy(t)
            if problem == "phase":
                next(e for e in changed["entries"] if e.get("state", "").endswith("[power=2]"))["phase"] = "input"
            if problem == "signal":
                changed["signal"][63] = 0
            if problem == "replacement":
                changed["entities"][-1]["id"] += 1
            if problem == "drift":
                changed["entities"][-1]["pos"][0] += 1e-8
            if problem == "grid":
                changed["entries"].append(dict(tick=f["ticks"], kind="set", pos=[1, 2, 0], state=p.AIR))
            if problem == "input":
                next(e for e in changed["entries"] if e["tick"] == 57 and e["kind"] == "set")["state"] = (
                    "minecraft:lever[face=wall,facing=south,powered=true]")
            self.assertFalse(p.score(f, changed, *args)["accepted"], problem)

    def test_prediction_limits(self):
        with ZipFile(p.HERE/"evidence.zip") as z:
            result = json.loads(z.read("results.json"))
        self.assertEqual(result["totals"]["unsupported_direct"], 96)
        self.assertEqual(result["totals"]["matches"], 104)
        self.assertEqual(result["totals"]["java"], 56)
        direct = result["results"]["plate_straight_0_23@r0"]["direct"]
        self.assertEqual(direct["order_difference"][1]["tick"], 9)
        self.assertFalse(direct["matched"])
        self.assertIsNone(direct["cart_difference"])


if __name__ == "__main__":
    unittest.main()
