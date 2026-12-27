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
