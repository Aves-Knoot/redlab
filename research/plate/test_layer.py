"""Offline physical-envelope, power and placement regressions for the centered relay."""
from copy import deepcopy
import json
import unittest
from zipfile import ZipFile

import layer as s


def case(mode="bottom", rotation=0, offset=0, hold=23):
    f = s.build(mode, rotation, offset, hold)
    with ZipFile(s.HERE/"layer.zip") as z:
        trace = json.loads(z.read("vanilla/"+f["id"]+".json"))
    return trace, f, mode, rotation, hold


class LayerTests(unittest.TestCase):
    def test_only_player_inputs(self):
        for args in s.cases():
            steps = s.build(*args)["stimuli"]
            self.assertTrue(all(x["action"] in ("use", "place", "destroy") for x in steps))
            self.assertEqual(sum(x.get("item") == "minecart" for x in steps), 2)
            clicks = [x for x in steps if x["tick"] >= s.FIRST]
            self.assertTrue(all(x["action"] == "use" and x["pos"] == clicks[0]["pos"] for x in clicks))
            self.assertEqual(len(clicks), 10)

    def test_guides_move_only_across_track(self):
        t, *args = case()
        before, after = [[e["pos"] for e in t["entities"] if e["tick"] == n] for n in (23, 36)]
        self.assertEqual(before, [[0.75, 3, 0.75], [2.25, 3, 0.75]])
        self.assertEqual(after, [[0.75, 3, 0.5], [2.25, 3, 0.5]])
        score = s.score(t, *args)
        self.assertEqual(score["bounds"]["interval"], [0.009999990463256836, 0.9900000095367432])
        self.assertTrue(score["complete_in_plane"])
        self.assertEqual(score["levels"][:3], [[64, "entities", 1], [74, "block_ticks", 2],
                                              [84, "block_ticks", 0]])

    def test_attachments_cost_space(self):
        bottom = s.score(*case("bottom", 1, 1))
        side = s.score(*case("side", 2, 0))
        load = s.score(*case("load", 3, 1))
        for row in (bottom, side, load):
            self.assertTrue(row["core_pass"])
            self.assertEqual(row["swept"]["core"], [3, 4, 1])
        self.assertEqual(bottom["swept"]["complete"], [3, 5, 1])
        self.assertEqual(side["swept"]["complete"], [3, 4, 2])
        self.assertEqual(load["swept"]["with_input"], [3, 4, 2])
        self.assertEqual(load["swept"]["complete"], [3, 4, 3])
        self.assertFalse(load["complete_in_plane"])
        self.assertTrue(load["loaded_output"])

    def test_signal_and_clearance_are_independent(self):
        for mode in ("single", "none"):
            row = s.score(*case(mode))
            self.assertTrue(row["accepted"])
            self.assertFalse(row["bounds"]["within_layer"])
            self.assertFalse(row["core_pass"])
        fast = s.score(*case("fast", hold=15))
        self.assertTrue(fast["bounds"]["within_layer"])
        self.assertFalse(fast["core_pass"])
        self.assertNotIn(2, [v for _, _, v in fast["levels"]])

    def test_mid_stroke_intrusion_or_drift(self):
        trace, *args = case()
        for field in ("aabb", "pos", "motion"):
            t = deepcopy(trace)
            sample = next(e for e in t["entities"] if e["tick"] == 62)
            if field == "aabb":
                sample[field][-1] = 1.0001
            else:
                sample[field][0] += 1e-7
            self.assertFalse(s.score(t, *args)["core_pass"], field)

    def test_preserve_differences(self):
        with ZipFile(s.HERE/"layer.zip") as z:
            records = json.loads(z.read("results.json"))
        self.assertEqual(records["totals"]["unsupported_direct"], 96)
        self.assertEqual(records["totals"]["matched"], 92)
        self.assertEqual(records["totals"]["complete"], 32)
        self.assertEqual(records["results"]["layer_plain_0_23@r0"]["shaped"]["order_difference"][1]["tick"], 24)


if __name__ == "__main__":
    unittest.main()
