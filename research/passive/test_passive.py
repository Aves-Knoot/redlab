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

    def test_handoff(self):
        for mode, count, clicks, tick in [
            ("handoff", 9, 56, 153),
            ("six", 6, 50, 137),
            ("trim", 6, 46, 129),
        ]:
            f, frames, tr = self.load(mode)
            self.assertEqual(f["size"], [6, 9, 1])
            self.assertEqual(len({tuple(s["pos"]) for s in f["stimuli"]}), count)
            self.assertEqual(v.score(f, frames, tr)["uses"], 3 * clicks)
            self.assertEqual(frames[0][0], tick)
            self.assertEqual(frames[1][2], {tuple(p[:3]): p[3] for p in f["blocks"]})
            self.assertIn("origin.offset(1,3,-3),origin.offset(3,5,3)", v.observe(mode))
            index = next(i for i, e in enumerate(tr["entries"]) if e["tick"] > tick)
            tr["entries"].insert(
                index, dict(tick=tick, kind="set", pos=[0, 4, 0], state=v.AIR)
            )
            with self.assertRaisesRegex(ValueError, "stage 15 differs"):
                v.score(f, frames, tr)

    def test_handoff_routes(self):
        import tempfile
        import handoff_search
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            d, routes, result = handoff_search.recover(Path(tmp))
            self.assertEqual(result, dict(status="matched", completed=105, checked=36))
            self.assertEqual(sum(r["evaluations"] for r in routes), 33344)
            self.assertEqual(len(d["ports"]), 9)
            self.assertEqual(d["bounds"], [6, 9])
            self.assertEqual(len(d["levers"]), 9)
            self.assertEqual(d["states"][0], d["states"][-1])

    def test_pruning(self):
        import prune

        result = prune.run()
        self.assertEqual(result["remaining_clicks"], 46)
        self.assertEqual(len(result["omissions"]), 6)
        self.assertTrue(
            all(
                x["status"] == "mismatch" and x["stage"] == 18
                for x in result["omissions"].values()
            )
        )
        self.assertEqual([len(r["options"]) for r in result["rounds"]], [33, 32, 32])
        self.assertEqual([r["passed"] for r in result["rounds"]], [[1, 9], [8], []])
        self.assertTrue(
            all(
                x["status"] in ("mismatch", "matched")
                for r in result["rounds"]
                for x in r["results"]
            )
        )

    def test_handoff_sweep(self):
        from itertools import product

        for i in range(6):
            f, _, tr = self.load("trim", i)
            visited = {tuple(p[:3]) for p in f["blocks"]} | {
                tuple(e["pos"]) for e in tr["entries"] if e["kind"] == "set"
            }
            gaps = set(product(range(6), range(9), [0])) - visited
            self.assertEqual(
                gaps,
                {
                    (x, y, 0)
                    for x, y in [(0, 1), (3, 0), (3, 7), (4, 7), (4, 8), (5, 0), (5, 8)]
                },
            )

    def test_passive_side_trigger(self):
        for i in (0, 2, 4):
            f, frames, tr = self.load("edge", i)
            self.assertEqual(v.score(f, frames, tr)["uses"], 126)
            self.assertNotIn([5, 2, 0], [e["pos"] for e in f["stimuli"]])
            self.assertTrue(
                any(
                    e["kind"] == "set"
                    and e["pos"] == [5, 2, 0]
                    and "powered=true" in e["state"]
                    for e in tr["entries"]
                )
            )

    def test_combined(self):
        from itertools import product

        for i in (0, 11):
            f, frames, tr = self.load("coupled", i)
            self.assertEqual(v.score(f, frames, tr)["uses"], 102)
            self.assertEqual(len(f["blocks"]), 45)
            self.assertEqual(
                {tuple(e["pos"]) for e in f["stimuli"]},
                {(0, 7, 0), (5, 6, 0), (4, 0, 0)},
            )
            swept = {tuple(p[:3]) for p in f["blocks"]} | {
                tuple(e["pos"]) for e in tr["entries"] if e["kind"] == "set"
            }
            self.assertEqual(set(product(range(6), range(9), [0])) - swept, {(5, 0, 0)})
            self.assertEqual(
                f["blocks"], sorted([*p, b] for p, b in frames[-1][-1].items())
            )

    def test_lower_search(self):
        import coupled_search as s
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "lower"
            s.run(out)
            self.assertEqual(
                v.c.read(out / "report.json"), v.c.read(v.HERE / "coupled_search.json")
            )

    def test_clocked_bounds(self):
        import coupled_search as s

        for key, value in (("clocked", 101), ("controls", [[4, 0], [0, 7]])):
            trial = s.clocked(False, 6)
            trial["route"][key] = value
            (result,) = s.batch([trial])
            self.assertEqual(result["status"], "error")
            self.assertIn("requires one lever", result["reason"])

    def test_coupled_deletions(self):
        import reduce_coupled as rc

        result = v.c.read(v.HERE / "cuts.json")
        self.assertEqual([list(e) for e in rc.fixture()], result["events"])
        self.assertEqual(
            result["rounds"][0]["counts"],
            dict(mismatch_80=179, mismatch_123=21, escape=1),
        )
        self.assertEqual(rc.batch([rc.make(rc.fixture())])[0]["status"], "matched")
        self.assertEqual([r["stage"] for r in result["omissions"].values()], [80] * 3)

    def test_one_input(self):
        import one_input as oi

        result = v.c.read(v.HERE / "one_input.json")
        self.assertEqual(result["counts"], dict(setup=1580, opening=620))
        self.assertEqual(result["hits"], [])
        fixtures = list(result["witnesses"].items())
        rows = oi.batch([oi.trial(*e["case"]) for name, e in fixtures])
        for (name, e), r in zip(fixtures, rows, strict=True):
            self.assertEqual(r, e["result"])
            stage, n = oi.grade(r)
            self.assertEqual(name, f"{stage}_{e['case'][0]}_{n}")

    def test_one_action_server_controls(self):
        import partial

        report = v.c.read(v.HERE / "partial.json")
        for i in range(8):
            f, _, tr = self.load("partial", i)
            row = report[f["name"]]
            self.assertEqual(partial.grade(f, tr), row["java"])
            self.assertTrue(row["events_equal"] and row["masks_equal"])
            self.assertEqual(row["java"], row["simulation"])
            self.assertEqual(row["java"]["peak"], (3, 2, 5, 2)[i % 4])
            self.assertFalse(row["java"]["full_ticks"])
            self.assertFalse(row["walkable_ticks"])
            self.assertEqual(row["idle240"], i % 2 == 1)
            self.assertTrue(row["java"]["setup"])
