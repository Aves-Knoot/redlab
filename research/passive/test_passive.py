"""Reproduce passive routes, inspect fixed Java observations and corrupt one condition at a time."""

import json
import unittest
from zipfile import ZipFile
import routes
import verify as v


class Passive(unittest.TestCase):
    def load(self, mode, index=0):
        f, frames = list(v.cases(mode))[index]
        with ZipFile(v.HERE.parents[1] / "evidence" / f"exchange-{mode}.zip") as z:
            t = json.loads(z.read(f"vanilla/{f['id']}.json"))
        return f, frames, t

    def test_routes(self):
        d, r = routes.solve()
        saved = json.loads((routes.HERE / "routes.json").read_bytes())
        self.assertEqual(r, saved["routes"])
        self.assertEqual(saved["counts"], dict(matched=90, mismatch=1508, escaped=82))
        choice = routes.splice(d, 4, 7, routes.timing(*routes.REFERENCE))
        self.assertEqual(choice, v.DRIVE)
        self.assertNotIn(routes.PUSH, [p for p, _, _ in choice["ports"]])
        raw = routes.splice(d, 4, 7, r[0]["result"]["path"])
        self.assertEqual(routes.batch([raw, choice]), saved["replays"])
        choice["steps"][4] = []
        self.assertNotEqual(routes.batch([choice])[0]["status"], "matched")

    def test_six_switches(self):
        f, frames, t = self.load("bank")
        self.assertEqual(len({tuple(s["pos"]) for s in f["stimuli"]}), 6)
        self.assertEqual(
            v.score(f, frames, t),
            json.loads((v.HERE / "bank.json").read_bytes())[f["name"]],
        )
        self.assertEqual(len(f["blocks"]), 49)
        self.assertEqual(f["size"], [7, 7, 2])

    def test_missing_use(self):
        f, frames, t = self.load("live")
        f["stimuli"].pop()
        with self.assertRaisesRegex(ValueError, "incomplete"):
            v.score(f, frames, t)

    def test_obstructed_opening(self):
        f, frames, t = self.load("bank")
        opened = next(tick for tick, i, _ in frames if i == 15)
        index = next(i for i, e in enumerate(t["entries"]) if e["tick"] > opened)
        t["entries"].insert(
            index, dict(tick=opened, kind="set", pos=[3, 3, 1], state=v.STONE)
        )
        with self.assertRaisesRegex(ValueError, "stage 15 differs"):
            v.score(f, frames, t)

    def test_escape(self):
        f, frames, t = self.load("live")
        t["entries"].insert(0, dict(tick=1, kind="set", pos=[7, 3, 0], state=v.STONE))
        with self.assertRaisesRegex(ValueError, "write outside"):
            v.score(f, frames, t)

    def test_split_late(self):
        f, frames, t = self.load("opposed", 1)
        self.assertEqual(len({tuple(s["pos"]) for s in f["stimuli"]}), 11)
        r = v.score(f, frames, t)
        self.assertEqual(r["late"], [64, 68, 160, 164, 256, 260])
        self.assertEqual(r["opens"], [60, 156, 252])

    def test_linked_bank(self):
        f, frames, tr = self.load("linked", 2)
        self.assertEqual(len(f["blocks"]), 52)
        self.assertEqual(len({tuple(e["pos"]) for e in f["stimuli"]}), 5)
        self.assertEqual(
            [
                e["tick"]
                for e in f["stimuli"]
                if e["pos"] == [3, 6, 1] and e["tick"] <= 136
            ],
            [25, 105],
        )
        self.assertEqual(v.score(f, frames, tr)["uses"], 84)

    def test_full_plane(self):
        for mode, count, clicks in (("single", 8, 34), ("paired", 6, 30)):
            with self.subTest(mode=mode):
                f, frames, tr = self.load(mode, 1)
                self.assertEqual(f["size"], [8, 7, 1])
                self.assertEqual(len({tuple(e["pos"]) for e in f["stimuli"]}), count)
                self.assertTrue(all(b[2] == 0 for b in f["blocks"]))
                self.assertEqual(v.score(f, frames, tr)["uses"], 3 * clicks)
                self.assertEqual(v.score(f, frames, tr)["opens"], [96, 232, 368])

    def test_early_close_is_detected(self):
        f, frames, tr = self.load("single", 1)
        at17 = next(g for _, i, g in frames if i == 17)
        at17[3, 3, 0] = at17.pop((5, 3, 0))
        with self.assertRaisesRegex(ValueError, "stage 17 differs"):
            v.score(f, frames, tr)

    def test_opposed_across_chunk(self):
        for index in (6, 7):
            f, frames, tr = self.load("through", index)
            self.assertEqual(f["size"][0], 1 + index % 2)
            r = v.through_tests().score(f, frames, tr)
            self.assertEqual(r["opens"], [180, 468, 756])
            self.assertEqual(r["uses"], 174 if index % 2 else 162)
