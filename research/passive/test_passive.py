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

    def test_overhead_storage(self):
        import loft
        import loft_search

        self.assertEqual(len(loft_search.recover()), 2)
        self.assertEqual(len(loft.SHELL), 72)
        for mode in ("loft", "loft3"):
            report = json.loads((v.HERE / f"{mode}.json").read_bytes())
            for index in (0, 7):
                with self.subTest(mode=mode, index=index):
                    f, frames, tr = self.load(mode, index)

                    def check():
                        return loft.grade(f, frames, tr, v.score)

                    self.assertEqual(report[f["name"]], check())
                    self.assertEqual(
                        [tr["probe"]["walkable"][t] for t, _, _ in frames],
                        [True, False] * 3,
                    )
                    if mode == "loft3":
                        g = {tuple(b[:3]): b[3] for b in tr["initial"]}
                        for e in tr["entries"]:
                            if e["tick"] > 61:
                                break
                            if e["kind"] == "set":
                                g[tuple(e["pos"])] = e["state"]
                        self.assertTrue(
                            all(g[x, 5, 3] == g[0, 5, 3] for x in range(1, 5))
                        )
                    event = next(
                        e
                        for e in tr["entries"]
                        if e["kind"] == "set"
                        and e["pos"] == [5, 2, 3]
                        and "true" in e["state"]
                    )
                    event["state"] = event["state"].replace("true", "false")
                    with self.assertRaisesRegex(ValueError, "side pulse"):
                        check()
                    event["state"] = event["state"].replace("false", "true")
                    shell = next(b for b in f["blocks"] if b[2] == 0)
                    tr["entries"].insert(
                        0, dict(tick=1, kind="set", pos=shell[:3], state=shell[3])
                    )
                    with self.assertRaisesRegex(ValueError, "off-plane write"):
                        check()

    def test_side_piston_feedback(self):
        import arc
        import ferry

        for mode, indices in [
            ("arc", [0, 5, 10, 15]),
            ("ferry", [0, 7]),
            ("ferry_auto", [0, 7]),
        ]:
            report = json.loads((v.HERE / f"{mode}.json").read_bytes())
            for index in indices:
                with self.subTest(mode=mode, index=index):
                    f, frames, tr = self.load(mode, index)
                    partial = mode == "arc"

                    def check():
                        if partial:
                            return arc.grade(f, frames, tr)
                        return ferry.grade(f, frames, tr, v.score)

                    self.assertEqual(report[f["name"]], check())
                    self.assertEqual(
                        [tr["probe"]["walkable"][t] for t, _, _ in frames],
                        [not partial, False] * 3,
                    )
                    pos = [1, 1, 0] if partial else [5, 3, 1]
                    event = next(
                        e
                        for e in tr["entries"]
                        if e["kind"] == "set"
                        and e["pos"] == pos
                        and "true" in e["state"]
                    )
                    event["state"] = event["state"].replace("true", "false")
                    with self.assertRaisesRegex(ValueError, "floor edges|side pulse"):
                        check()

    def test_arc_retiming(self):
        import arc_search as a

        bad, good = a.batch([a.request(()), a.request((16, 20))])
        self.assertEqual((bad["status"], bad["stage"]), ("mismatch", 71))
        self.assertEqual(good["checked"], 6)

    def test_four_stone_transfer(self):
        import ferry_search as s
        import tempfile
        from pathlib import Path

        report = json.loads((v.HERE / "ferry_search.json").read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            for key, start, goal in [
                ("opening", s.CLOSED, s.OPEN),
                ("closing", s.OPEN, s.CLOSED),
            ]:
                result = s.solve(start, goal, Path(tmp) / "STOP")
                self.assertEqual(report[key], json.loads(json.dumps(result)))
                world = start
                for action in result["actions"]:
                    world = s.advance(world, action, s.BOUNDS)
                self.assertEqual(world, goal)

    def test_single_lever_release(self):
        import release

        for mode, index in [
            ("release", 0),
            ("release24", 0),
            ("release24", 7),
            ("release_feed", 1),
            ("shared", 0),
            ("shared", 4),
            ("shared", 11),
            ("thin", 0),
            ("thin", 4),
            ("thin", 11),
            ("thin_core", 0),
            ("thin_core", 3),
            ("thin_core", 7),
        ]:
            with self.subTest(mode=mode, index=index):
                f, frames, tr = self.load(mode, index)
                row = release.grade(f, frames, tr, v.score)
                self.assertEqual(
                    row, json.loads((v.HERE / f"{mode}.json").read_bytes())[f["name"]]
                )
                self.assertEqual(row["uses"] - row.get("disturbances", 0), 6)
                self.assertEqual(
                    [tr["probe"]["walkable"][t] for t, _, _ in frames],
                    [False, True] * 3,
                )
                # Corrupt a transient edge. All endpoint states still agree.
                depth = {"thin": 3, "thin_core": 1, "shared": 3, "release": 8}.get(
                    mode, 4
                )
                pos = [10, 7, 6] if mode == "shared" else [7, 5, depth]
                event = next(
                    e for e in tr["entries"] if e["kind"] == "set" and e["pos"] == pos
                )
                event["state"] = event["state"].replace("powered=true", "powered=false")
                with self.assertRaisesRegex(ValueError, "driver"):
                    release.grade(f, frames, tr, v.score)

    def test_release_circuit(self):
        import release_search as search

        selected = {(11, 11, 12, 17, 10), (10, 10, 11, 16, 9)}
        cases = {key: d for key, d in search.jobs() if key in selected}
        bad, good = search.batch([cases[key] for key in sorted(cases)])
        self.assertEqual((bad["status"], bad["tick"]), ("mismatch", 216))
        self.assertEqual(good, dict(status="matched", checked=6))

    def test_shared_delays(self):
        import release_search as search
        import shared

        selected = [shared.DEFAULT_DELAYS, (None, 2, 1, 2), (None, 2, 1, 1)]
        cases = {
            key: d
            for omit in (False, True)
            for key, d in search.shared_jobs(omit)
            if key in selected
        }
        self.assertEqual(len(cases[selected[0]][0]["blocks"]), 366)
        self.assertEqual(len(cases[selected[1]][0]["blocks"]), 358)
        original, simpler, early = search.batch([cases[key] for key in selected])
        self.assertEqual(original, dict(status="matched", checked=6))
        self.assertEqual(simpler, original)
        self.assertEqual((early["status"], early["tick"]), ("mismatch", 216))

    def test_hall_faces(self):
        from hall_faces import enclosed_faces

        for mode, expected in (("thin", (90, 84)), ("thin_core", (42, 36))):
            f, frames = next(v.cases(mode))
            depth = f["size"][2]
            for (_, stage, grid), count in zip(frames[:2], expected, strict=True):
                closed = stage == 20
                self.assertEqual(enclosed_faces(grid, v.STONE, depth, closed), count)
                for point in [(1, 4, 0), (3, 6, depth - 1), (3, 4, depth // 2)]:
                    wrong = grid | {point: "minecraft:glass"}
                    with self.assertRaisesRegex(ValueError, "exposed|obstructed"):
                        enclosed_faces(wrong, v.STONE, depth, closed)
                with self.assertRaisesRegex(ValueError, "opacity"):
                    enclosed_faces(grid, "minecraft:glass", depth, closed)

    def test_three_layer_controller(self):
        import release_search as search
        import thin
        from export_sequencer import source

        full, _ = next(v.cases("thin"))
        core, targets = next(v.cases("thin_core"))
        self.assertEqual(core["size"], [22, 9, 3])
        self.assertEqual(len(core["blocks"]), 240)
        self.assertEqual(len(full["blocks"]) - len(core["blocks"]), 48)
        self.assertTrue(
            all(
                tuple(b[:3]) in thin.SHELL
                for b in full["blocks"]
                if b[2] not in (2, 3, 4)
            )
        )
        layout = source(core)
        export = v.HERE.parents[1] / "discoveries" / "three-thin" / "layers.json"
        stored = json.loads(export.read_bytes())
        for field in ("layers", "palette", "stimuli", "ticks"):
            self.assertEqual(layout[field], stored[field])
        # Confirm the two passing settings, then move each branch one tick early.
        trials = {
            (3, 4, 12, 3),
            (3, 4, 12, 4),
            (2, 4, 12, 3),
            (3, 3, 12, 3),
            (3, 4, 11, 3),
            (3, 4, 12, 5),
        }
        jobs = {key: job for key, job in search.thin_jobs() if key in trials}
        rows = search.batch(list(jobs.values()))
        report = json.loads((v.HERE / "thin_search.json").read_bytes())
        self.assertEqual(set(jobs), trials)
        for key, row in zip(jobs, rows, strict=True):
            if list(key) in report["matched"]:
                self.assertEqual(row, dict(status="matched", checked=6))
            else:
                self.assertEqual(row["status"], "mismatch")
        self.assertEqual(report["matched"], [[3, 4, 12, 3], [3, 4, 12, 4]])
        # Run the compact door from the powered snapshot as a separate simulator control.
        closed = core | dict(blocks=sorted([*k, b] for k, b in targets[0][2].items()))
        swapped = [(t, k, targets[int(k == 20)][2]) for t, k, g in targets]
        self.assertEqual(
            search.batch([(closed, swapped)]), [dict(status="matched", checked=6)]
        )

    def test_roof_inputs(self):
        import crown

        for mode, uses in (("crown", 30), ("crown7", 36)):
            report = json.loads((v.HERE / f"{mode}.json").read_bytes())
            for i in range(8):
                with self.subTest(mode=mode, index=i):
                    f, frames, tr = self.load(mode, i)
                    row = crown.grade(f, frames, tr, v.score)
                    self.assertEqual(row, report[f["name"]])
                    self.assertEqual((row["uses"], row["wall_cells"]), (uses, 72))
                    self.assertEqual(len(row["side"]), 18 if mode == "crown" else 24)
                    if mode == "crown":
                        indices = [
                            j
                            for j, e in enumerate(tr["entries"])
                            if e["tick"] == 2
                            and e["kind"] == "set"
                            and e["pos"] in ([7, 6, 3], [6, 7, 3])
                        ]
                        a, b = indices
                        entries = tr["entries"]
                        entries[a], entries[b] = entries[b], entries[a]
                        with self.assertRaisesRegex(ValueError, "first pulse order"):
                            crown.grade(f, frames, tr, v.score)
                    else:
                        event = next(
                            e
                            for e in tr["entries"]
                            if e["kind"] == "set" and e["pos"] == [0, 5, 3]
                        )
                        event["state"] = event["state"].replace(
                            "powered=true", "powered=false"
                        )
                        with self.assertRaisesRegex(ValueError, "observer phase left"):
                            crown.grade(f, frames, tr, v.score)

    def test_extra_toggles(self):
        import crown as m
        from crown_search import trial, batch

        wide, failed, narrow = batch(
            [trial(False, m.OPEN), trial(True, m.OPEN), trial(True, m.NARROW_OPEN)]
        )
        self.assertEqual((wide["checked"], narrow["checked"]), (6, 6))
        self.assertEqual(failed["status"], "mismatch")

    def test_single_close_only(self):
        import oneclose

        report = json.loads((v.HERE / "oneclose.json").read_bytes())
        for i in range(4):
            f, frames, tr = self.load("oneclose", i)
            row = oneclose.grade(f, frames, tr)
            self.assertEqual(row, report[f["name"]])
            self.assertEqual(row["closed_panels"], 9)
            self.assertEqual(len(row["blocked_after_release"]), 3 if frames[1] else 4)
            self.assertEqual(len(row["storage_errors"]), 0 if frames[1] else 3)
            self.assertEqual(
                [tr["probe"]["walkable"][t] for t in (0, 48, 134)], [True, False, False]
            )
            event = next(
                e for e in tr["entries"] if e["kind"] == "set" and e["pos"] == [6, 1, 3]
            )
            event["tick"] += 1
            with self.assertRaisesRegex(ValueError, "pulse timing"):
                oneclose.grade(f, frames, tr)
            event["tick"] -= 1
            tr["entries"].append(dict(kind="set", tick=134, pos=[3, 4, 3], state=v.AIR))
            with self.assertRaisesRegex(ValueError, "failed opening"):
                oneclose.grade(f, frames, tr)

    def test_open_start_relay(self):
        import riser8 as m

        for mode, n in (("riser8", 30678), ("riser8fast", 30630)):
            report = json.loads((v.HERE / f"{mode}.json").read_bytes())
            for index in range(4):
                with self.subTest(mode=mode, index=index):
                    f, frames, tr = self.load(mode, index)
                    row = m.grade(f, frames, tr, v.score)
                    self.assertEqual(row, report[f["name"]])
                    self.assertEqual((row["events"], row["uses"]), (n, 48))
                    self.assertEqual(
                        [tr["probe"]["walkable"][t] for t, _, _ in frames],
                        [False, True] * 3,
                    )
                    frames[1][2].pop((2, 7, 0))
                    with self.assertRaisesRegex(ValueError, "open reset targets"):
                        m.grade(f, frames, tr, v.score)
                    frames[1][2].update(frames[-1][2])
                    event = next(
                        e
                        for e in tr["entries"]
                        if e["kind"] == "set" and e["pos"] == [7, 1, 0]
                    )
                    event["state"] = event["state"].replace(
                        "powered=true", "powered=false"
                    )
                    with self.assertRaisesRegex(ValueError, "relay timing"):
                        m.grade(f, frames, tr, v.score)

    def test_side_spacing(self):
        import riser8 as m
        from riser8_search import trial, batch

        shared = sorted(m.pulses(3, 25, 47) + [(8, m.A)])
        good, bad, closed = batch([trial(), trial(cl=shared), trial(closed_first=True)])
        self.assertEqual(good["checked"], 6)
        self.assertEqual(bad["status"], "mismatch")
        self.assertEqual((closed["status"], closed["stage"]), ("mismatch", 0))

    def test_floor_sensor(self):
        f, frames, tr = self.load("valve")
        row = v.score(f, frames, tr, floor_offset=0)
        self.assertEqual(
            row, json.loads((v.HERE / "valve.json").read_bytes())[f["name"]]
        )
        self.assertEqual(row["uses"], 72)
        self.assertEqual(len({tuple(e["pos"]) for e in f["stimuli"]}), 3)
        hits = [
            e["tick"]
            for e in tr["entries"]
            if e["kind"] == "set"
            and e["pos"] == [0, 1, 0]
            and "phase=active" in e["state"]
        ]
        self.assertEqual(hits[:5], [6, 53, 116, 159, 223])

    def test_delay_line(self):
        import riser
        import outline

        for mode, layout in (
            ("riser", riser),
            ("outline", outline),
            ("burst", outline),
        ):
            with self.subTest(mode=mode):
                f, frames, tr = self.load(mode, 7)
                row = layout.grade(f, frames, tr, v.score)
                self.assertEqual(
                    row, json.loads((v.HERE / f"{mode}.json").read_bytes())[f["name"]]
                )
                self.assertEqual((row["uses"], len(row["ceiling"])), (66, 18))
                # Invert an intermediate write. The next write restores the
                # expected state before any endpoint can detect the fault.
                event = next(
                    e
                    for e in tr["entries"]
                    if e["kind"] == "set" and tuple(e["pos"]) == layout.LAST
                )
                event["state"] = event["state"].replace("powered=false", "powered=true")
                with self.assertRaisesRegex(ValueError, "ceiling signal"):
                    layout.grade(f, frames, tr, v.score)

    def test_one_layer_timing(self):
        import outline
        import outline_search as search

        op, cl = outline.pulse(175)
        self.assertEqual(op[outline.F][:6], cl[outline.F])
        self.assertTrue(all(t % 2 == 1 for ts in op.values() for t in ts))
        good, early = search.batch([search.rig(op, cl), search.rig(dropper=True)])
        self.assertEqual(good.get("checked"), 6)
        self.assertEqual(good["status"], "matched")
        self.assertEqual(early["status"], "mismatch")
        self.assertEqual(early["diff"][0], [[4, 4], v.STONE, v.AIR])

    def test_generated_triplet(self):
        import branch
        import triplet

        for mode, layout, uses in (("triplet", triplet, 36), ("branch", branch, 30)):
            with self.subTest(mode=mode):
                f, frames, tr = self.load(mode)
                row = layout.grade(f, frames, tr, v.score)
                self.assertEqual(
                    row, json.loads((v.HERE / f"{mode}.json").read_bytes())[f["name"]]
                )
                self.assertEqual(row["uses"], uses)
                event = next(
                    e
                    for e in tr["entries"]
                    if e["kind"] == "set" and tuple(e["pos"]) == triplet.REAR
                )
                event["state"] = event["state"].replace("powered=true", "powered=false")
                with self.assertRaisesRegex(ValueError, "delayed pulses"):
                    layout.grade(f, frames, tr, v.score)

    def test_3d_prescreen(self):
        import branch
        import branch_search as search
        import sequencer

        bad = branch.case(v.build, v.lever, 175, 0, 0, delay=3, cycles=1)
        good = branch.case(v.build, v.lever, 175, 0, 0, cycles=1)
        broken = sequencer.case(v.build, v.lever, 0, 0, cycles=1, high=(41, 52, 88, 89))
        timed = sequencer.case(v.build, v.lever, 0, 0, cycles=1)
        a, b, c, d = search.batch([bad, good, broken, timed])
        self.assertEqual(
            [x["status"] for x in (a, b, c, d)],
            ["mismatch", "matched", "mismatch", "matched"],
        )
        self.assertEqual([a["tick"], c["tick"]], [240, 240])
        self.assertEqual([b["checked"], d["checked"]], [2, 2])
        f, frames = good
        f["stimuli"][1]["tick"] = 1
        self.assertEqual(search.batch([(f, frames)])[0]["reason"], "bad clicks")

    def test_sequencer(self):
        import sequencer

        f, frames, tr = self.load("passage", 1)
        row = sequencer.grade_passage(f, frames, tr, v.score)
        self.assertEqual(
            row, json.loads((v.HERE / "passage.json").read_bytes())[f["name"]]
        )
        self.assertEqual((row["uses"], row["wall_cells"]), (6, 336))
        self.assertEqual(len(f["blocks"]), 1034)
        event = next(
            e
            for e in tr["entries"]
            if e["kind"] == "set" and e["pos"] == [21, 7, sequencer.GATE]
        )
        event["state"] = event["state"].replace("powered=true", "powered=false")
        with self.assertRaisesRegex(ValueError, "timing at"):
            sequencer.grade_passage(f, frames, tr, v.score)

    def test_noise_displaces_panel(self):
        import sequencer

        f, frames, tr = self.load("passage_noise")
        row = sequencer.grade_noise(f, frames, tr)
        self.assertFalse(row["stable_closed"])
        self.assertEqual(row["displaced"], [[3, 4, 0], [4, 4, 0]])
        tr["entries"].append(dict(tick=240, kind="set", pos=[4, 4, 0], state=v.STONE))
        with self.assertRaisesRegex(ValueError, "disturbance outcome"):
            sequencer.grade_noise(f, frames, tr)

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

    def test_behavior_archive(self):
        import settled as s

        report = v.c.read(v.HERE / "settled.json")
        self.assertEqual(sum(report["counts"].values()), report["rounds"] * 192)
        self.assertEqual(report["hits"], [])
        self.assertEqual(report["errors"], {})
        self.assertEqual(
            sum(report["returns"].values()),
            sum(report["histogram"].get(f"quiet_{k}", 0) for k in range(3, 10)),
        )
        self.assertEqual(len(s.PADS), 17)
        self.assertEqual(
            len(
                {(e["phase"], tuple(map(tuple, e["free"]))) for e in report["archive"]}
            ),
            len(report["archive"]),
        )
        for i in (0, 47, 71):
            row = report["archive"][i]
            a, b = s.batch([s.layout(row["gene"], reset) for reset in (False, True)])
            phase, (free, rim, wrong) = s.metric(a)
            self.assertEqual(
                (phase, list(map(list, free)), rim, wrong),
                (row["phase"], row["free"], row["frame"], row["wrong"]),
            )
            self.assertEqual(
                (b["status"], len(b.get("diff", []))),
                (row["return_status"], row["return_diff"]),
            )

    def test_one_click_return(self):
        import returning

        report = v.c.read(v.HERE / "returning.json")
        for i in range(12):
            f, _, tr = self.load("returning", i)
            result = report[f["name"]]
            measured = returning.grade(f, tr)
            self.assertEqual(result["java"], measured)
            self.assertTrue(result["events_equal"] and result["masks_equal"])
            self.assertEqual(result["simulation"], measured)
            self.assertFalse(measured["escaped"])
            self.assertTrue(measured["setup"])
            self.assertFalse(measured["full_ticks"])
            self.assertFalse(result["walkable_ticks"])
            first, last = measured["endpoints"]
            if i % 6 < 2:
                self.assertEqual(first["last_write"], 32)
                self.assertEqual(len(first["clear"]), 6)
                self.assertEqual(len(last["clear"]), 4)
                self.assertEqual(result["idle"], [True, True])
            self.assertEqual(last["closed_grid"], i % 6 in (2, 3))
            f["stimuli"].pop()
            with self.assertRaisesRegex(ValueError, "input drift"):
                returning.grade(f, tr)

    def test_side_search(self):
        import bridge
        import wool

        report = v.c.read(v.HERE / "bridge.json")
        self.assertEqual(sum(report["phases"].values()), 672)
        self.assertEqual(report["returns"], {"matched": 2, "mismatch": 230})
        self.assertFalse(report["errors"])
        for row in report["winners"]:
            config = row["config"]
            opening, reset = bridge.batch(
                [bridge.trial(config, ret) for ret in (False, True)]
            )
            self.assertEqual(bridge.metric(opening)[0], "quiet")
            self.assertEqual(len(bridge.metric(opening)[1][0]), 4)
            self.assertEqual(reset["checked"], 3)
            self.assertEqual(reset["status"], "matched")
            blocks = bridge.trial(config)["states"][0]
            self.assertEqual(
                {(x, y): b for x, y, b in blocks}, wool.grid(config[0], config[2])
            )

    def test_wool_controls(self):
        import returning

        report = v.c.read(v.HERE / "wool.json")
        for i in range(8):
            f, _, tr = self.load("wool", i)
            measured = returning.grade(f, tr, 4)
            row = report[f["name"]]
            self.assertEqual(row["java"], measured)
            self.assertEqual(row["simulation"], measured)
            self.assertTrue(row["events_equal"] and row["masks_equal"])
            self.assertTrue(measured["setup"])
            self.assertFalse(
                measured["escaped"] or measured["full_ticks"] or row["walkable_ticks"]
            )
            variant = i % 4
            self.assertEqual(row["idle"], [variant != 3] * 4)
            for j, e in enumerate(measured["endpoints"]):
                self.assertEqual(e["closed_grid"], variant != 3 and j % 2 == 1)
                if variant != 3:
                    self.assertEqual(e["last_write"] - 120 * j, (10, 59, 39)[variant])
                    if j % 2 == 0:
                        cells = [[2, 5], [3, 4], [3, 5]]
                        if variant:
                            cells.insert(1, [3, 3])
                        self.assertEqual(e["clear"], cells)

    def test_forked_input(self):
        import forked

        report = v.c.read(v.HERE / "forked.json")
        for i in range(12):
            f, _, tr = self.load("forked", i)
            row = report[f["name"]]
            self.assertEqual(
                forked.returning.grade(f, tr, 4)["endpoints"], row["java"]["endpoints"]
            )
            self.assertEqual(row["java"], row["simulation"])
            self.assertTrue(row["events_equal"] and row["masks_equal"])
            self.assertEqual(row["idle"], [True] * 4)
            self.assertFalse(row["walkable_ticks"])
            self.assertTrue(row["java"]["setup"])
            self.assertFalse(
                row["java"]["escaped"]
                or row["java"]["external_motion"]
                or row["java"]["full_ticks"]
            )
            self.assertEqual(
                row["java"]["repeater"],
                [[2, False], [122, True], [242, False], [362, True]]
                if i % 3 == 2
                else [],
            )
            for j, e in enumerate(row["java"]["endpoints"]):
                self.assertEqual(e["last_write"] - j * 120, 36 if i % 3 == 2 else 43)
                self.assertEqual(e["closed_grid"], j % 2 == 1)
                if j % 2 == 0:
                    expected = [[1, 3], [2, 3], [2, 5], [3, 3], [3, 4], [3, 5]]
                    if i % 6 >= 3:
                        expected.insert(1, [1, 5])
                    self.assertEqual(e["clear"], expected)
        tr["entries"] = [
            e
            for e in tr["entries"]
            if not (e["kind"] == "set" and e["pos"] == [5, 6, 1])
        ]
        with self.assertRaisesRegex(ValueError, "repeater output"):
            forked.compare(f, tr, dict(tr, powers=tr["probe"]["powers"]))

    def test_restored_frame(self):
        import fork_search as s

        d = s.test(s.SENSE[0], s.STORAGE)
        self.assertEqual(d["states"][0], d["states"][6])
        self.assertNotIn([3, 2], [e[:2] for e in d["states"][0]])
        self.assertIn([3, 2, "minecraft:stone"], d["states"][3])

    def test_side_disturbance(self):
        import disturb

        report = v.c.read(v.HERE / "disturb.json")
        for i in range(6):
            f, _, tr = self.load("disturb", i)
            row = report[f["name"]]
            self.assertEqual(
                row["java"],
                disturb.compare(f, tr, dict(tr, powers=tr["probe"]["powers"]))["java"],
            )
            self.assertEqual(row["java"], row["simulation"])
            self.assertTrue(row["events_equal"] and row["masks_equal"])
            shield = i % 3 == 2
            self.assertEqual(
                row["java"]["sensor_activations"], [] if shield else [3, 123]
            )
            self.assertEqual(row["java"]["door_writes"], 0 if shield else 213)
            self.assertEqual(
                row["java"]["endpoints"][0]["clear"],
                [] if shield else [[1, 3], [2, 3], [3, 3]],
            )
            self.assertTrue(row["java"]["endpoints"][1]["closed_grid"])

    def test_fork_search(self):
        import fork_search as s
        from collections import Counter

        report = v.c.read(v.HERE / "fork_search.json")
        counts = Counter(k for k, _, _ in s.variants())
        self.assertEqual(counts, dict(restored=4224, lower=12, upper=256))
        for key, row in report.items():
            self.assertEqual(sum(row["counts"].values()), counts[key])
            self.assertFalse(row["errors"])
            self.assertEqual(len(row["wins"]), row["returns"].get("matched", 0))
            for case in row["wins"] + [e for e in [row["first_miss"]] if e]:
                edits = {(x, y): b for x, y, b in case["edits"]}
                a, b = s.batch(
                    [s.test(case["sensor"], edits, ret) for ret in (False, True)]
                )
                free, frame, wrong = s.metric(a)[1]
                self.assertEqual([list(map(list, free)), frame, wrong], case["opening"])
                self.assertEqual(b, case["outcome"])

    def test_fork_motion(self):
        import fork_motion as motion

        report = v.c.read(v.HERE / "fork_motion.json")
        self.assertEqual(
            report["start"], sorted([*p, b] for p, b in motion.start().items())
        )
        self.assertEqual(sum(report["histogram"].values()), report["states"])
        self.assertEqual(report["never_empty"], [[1, 4], [2, 4]])
        self.assertEqual(max(map(int, report["histogram"])), 7)

    def test_transfer_initialization(self):
        import extract

        saved = v.c.read(v.HERE / "extract.json")
        for i in range(4):
            f, _, tr = self.load("extract", i)
            r = saved[f["name"]]
            self.assertEqual(extract.grade(f, tr), r["java"])
            self.assertEqual(r["simulation"], r["java"])
            self.assertTrue(
                r["events_equal"] and r["masks_equal"] and r["java"]["initial"]
            )
            self.assertEqual(tr["probe"]["settle"], f["settle"])
            first = (
                []
                if f["settle"] == 8
                else [
                    [2, 4, 0, None, "minecraft:stone"],
                    [3, 6, 0, "minecraft:stone", None],
                ]
            )
            self.assertEqual(r["java"]["deltas"], [first] + [[]] * 5)

    def test_dual_routes(self):
        import swap_search as s

        def cells(i):
            return [
                [1, 0, "minecraft:sticky_piston[extended=false,facing=up]"],
                [2, 0, "minecraft:observer[facing=east,powered=false]"],
                [3, 1, "minecraft:stone"],
                [1, i, "minecraft:stone"],
            ]

        p = [3, 0]
        d = dict(
            states=[cells(2), cells(1), cells(2)],
            steps=[[], []],
            ports=[[p, [3, 1], False]],
            levers={"3,0": "ceiling"},
            delay=8,
            pulse=1,
            bounds=[6, 9],
            cycles=3,
        )
        for i in (0, 1):
            route = {
                "from": i,
                "to": i + 1,
                "swap": True,
                "controls": [p],
                "depth": 6,
                "limit": 40,
                "clocked": 20,
            }
            result = s.batch([dict(d, route=route)])[0]
            self.assertEqual(result["status"], "reached")
            self.assertEqual(result["clicks"], [[1, 1], [4, 1]])
        d.update(
            states=[cells(2), [], cells(1), [], cells(2)],
            steps=[[[p, "+"]], [[p, "-"]]] * 2,
            durations=[3, 10] * 2,
            checkpoints=[2, 4],
        )
        self.assertEqual(s.batch([d])[0]["checked"], 6)
        self.assertEqual(s.batch([s.query(2101, 6)])[0]["status"], "error")
        self.assertEqual(s.batch([s.replay(s.SAME, s.SAME)])[0]["checked"], 6)
        self.assertEqual(s.batch([s.replay(s.q.LOW_OPEN, s.RETIME)])[0]["checked"], 6)
        self.assertEqual(
            s.batch([s.replay(s.q.LOW_OPEN, s.q.LOW_OPEN)])[0]["status"], "mismatch"
        )

    def test_repeated_lower_program(self):
        import swap

        saved = v.c.read(v.HERE / "swap.json")
        for i in range(8):
            f, frames, tr = self.load("swap", i)
            r = v.score(f, frames, tr)
            self.assertEqual(saved[f["name"]], r)
            self.assertEqual(r["uses"], 162 if i < 4 else 114)
            self.assertEqual(len(r["opens"]), 3)
            ticks = [e["tick"] for e in f["stimuli"] if e["pos"] == [4, 0, 0]]
            a, b = (swap.SAME, swap.SAME) if i < 4 else (swap.q.LOW_OPEN, swap.RETIME)
            for expected in (a, b) * 3:
                self.assertEqual(
                    [n - ticks[0] + 1 for n in ticks[: len(expected)]], expected
                )
                ticks = ticks[len(expected) :]
            self.assertFalse(ticks)

    def test_gap_constraints(self):
        import cadence_search as s

        cases = [
            s.route("close", gaps)
            for gaps in ([2, 4, 6, 8], [2, 2], [4, 2], [0], [41], [4])
        ]
        good, *bad, miss = s.batch(cases)
        self.assertEqual(good["clicks"], s.c.CLOSE)
        for r in bad:
            self.assertEqual(r["status"], "error")
            self.assertIn("gaps require", r["reason"])
        self.assertEqual(miss["status"], "miss")
        for key, (a, b) in s.c.PROGRAMS.items():
            d = s.replay(a, b)
            normal, control = s.batch([s.drive(d), s.drive(d, True)])
            self.assertEqual(normal["checked"], 6, key)
            self.assertEqual(control["stage"], len(a), key)

    def test_repeater_edges(self):
        import cadence

        saved = v.c.read(v.HERE / "cadence.json")
        self.assertEqual(len(saved), 12)
        for i in range(12):
            f, frames, tr = self.load("cadence", i)
            score = v.score(f, frames, tr)
            score["lower_edges"] = cadence.edges(f, tr)
            self.assertEqual(score, saved[f["name"]])
            self.assertEqual(score["uses"], score["lower_edges"] + 54)
            self.assertEqual(score["late"], [])
            self.assertTrue(all(tr["probe"]["walkable"][t] for t in score["opens"]))
        edge = next(
            e for e in tr["entries"] if e["kind"] == "set" and e["pos"] == [5, 1, 0]
        )
        edge["tick"] += 1
        with self.assertRaisesRegex(ValueError, "repeater waveform"):
            cadence.edges(f, tr)

    def test_periodic_lower_negative_controls(self):
        import cadence_period as s

        saved = v.c.read(v.HERE / "cadence_period.json")
        self.assertEqual(sum(saved["counts"].values()), sum(1 for _ in s.patterns()))
        self.assertEqual(len(saved["openings"]), 3)
        for row in saved["openings"]:
            a = row["opening"]
            self.assertEqual(tuple(a), s.pattern(row["gaps"], len(a) // 2))
            self.assertFalse(row["wins"])
            self.assertEqual(sum(row["rotations"].values()), 15 * len(row["gaps"]))
            fail, ok = s.batch([s.drive(s.replay(a, b)) for b in (a, s.c.CLOSE)])
            self.assertEqual((fail["status"], fail["stage"]), ("mismatch", 2 * len(a)))
            self.assertEqual(ok, row["separate_close"])
            self.assertEqual(ok["checked"], 6)

    def test_synchronized_inputs(self):
        import tandem_search as s
        from lag_search import trial
        from copy import deepcopy

        saved = v.c.read(v.HERE / "tandem_search.json")
        r = s.batch([s.route(False), s.route(True)])
        self.assertEqual(r, [saved["opening"], saved["closing"]])
        self.assertEqual(
            s.batch([s.queued(4), s.queued(5), s.transient()]), saved["transient"]
        )
        self.assertEqual(
            [d["status"] for d in saved["transient"]], ["matched", "mismatch", "miss"]
        )
        self.assertEqual(set(saved["orders"].values()), {"matched"})
        original = [
            saved["opening"]["clicks"],
            s.t.PAIR_OPEN,
            saved["closing"]["clicks"],
            s.t.PAIR_CLOSE,
        ]
        orders = list(saved["initial_orders"])
        for plan, field in [(original, "initial_orders"), (s.t.PROGRAM, "orders")]:
            self.assertEqual(
                [
                    r["status"]
                    for r in s.batch([s.cycle(plan, order=o) for o in orders])
                ],
                [saved[field][o] for o in orders],
            )
        self.assertEqual(s.batch([s.cycle(s.t.PROGRAM)])[0]["checked"], 6)
        baseline = trial("F", 1, True)
        invalid = []
        for change in [
            {"controls": [s.POS["H"]] * 2},
            {"delayed": [s.POS["F"], 33]},
            {"fixed": [[1, s.POS["H"]]]},
            {"fixed": [[1, s.POS["F"]]]},
            {"delayed": None, "fixed": [[2, s.POS["F"]], [1, s.POS["F"]]]},
        ]:
            d = deepcopy(baseline)
            d["route"].update(change)
            invalid.append(d)
        self.assertTrue(all(r["status"] == "error" for r in s.batch(invalid)))

    def test_delayed_click_queue(self):
        import tandem_search as s
        from lag_search import trial

        d = trial("F", 4, False)
        # Two linked toggles and a delayed copy, all on isolated stone pads.
        positions = [[0, 0], [2, 0], [4, 0]]
        d.update(
            ports=[[p, [p[0], 1], False] for p in positions],
            checkpoints=[1],
            durations=[5],
            levers={f"{x},0": "ceiling" for x, _ in positions},
            states=[[[p[0], 1, "minecraft:stone"] for p in positions]] * 2,
            steps=[[[p, "+"] for p in positions]],
        )
        d["route"].update(
            to=1, controls=positions[:2], delayed=[positions[2], 4], clocked=5
        )
        hit = s.batch([d])[0]
        self.assertEqual(hit["clicks"], [1])
        self.assertEqual(hit["depth"], 5)
        d["route"]["clocked"] = 4
        self.assertEqual(s.batch([d])[0]["status"], "miss")

    def test_tandem_uses(self):
        import tandem as t
        from reduce_coupled import POS

        saved = v.c.read(v.HERE / "tandem.json")
        for i in range(8):
            f, frames, tr = self.load("tandem", i)
            result = v.score(f, frames, tr)
            self.assertEqual(result, saved[f["name"]])
            self.assertEqual(result["uses"], 156)
            self.assertFalse(result["late"])
            times = {
                k: [e["tick"] for e in f["stimuli"] if tuple(e["pos"][:2]) == p]
                for k, p in POS.items()
            }
            self.assertEqual(times["H"], times["K"])
            self.assertEqual(
                len(times["H"]), 3 * (len(t.PAIR_OPEN) + len(t.PAIR_CLOSE))
            )
            self.assertFalse(set(times["H"]) & set(times["F"]))
            self.assertTrue(all(tr["probe"]["walkable"][n] for n in result["opens"]))

    def test_listen_replay(self):
        import listen_search as s

        saved = v.c.read(v.HERE / "listen_search.json")
        self.assertEqual(saved["rounds"][-1]["program"], s.s.PROGRAM)
        self.assertEqual(saved["rounds"][-1]["matched"], 0)
        self.assertEqual(len(list(s.cuts(s.s.PROGRAM))), 154)
        self.assertEqual(
            s.batch([s.replay(s.s.PROGRAM, n) for n in (40, 80)]), saved["controls"]
        )
        self.assertTrue(all(r["checked"] == 6 for r in saved["controls"]))
        for field, value in [("clocked", 191), ("depth", 37), ("beam_seed", 0)]:
            d = s.route(False)
            d["route"][field] = value
            self.assertEqual(s.batch([d])[0]["status"], "error")
        d = s.route(False)
        d["route"].update(limit=10, clocked=38)
        a, b = s.batch([d, d])
        self.assertEqual(a, b)
        self.assertGreater(a["dropped"], 0)
        self.assertEqual(a["peak"], 10)

    def test_two_levers(self):
        saved = v.c.read(v.HERE / "listen.json")
        for i in range(4):
            f, frames, tr = self.load("listen", i)
            result = v.score(f, frames, tr)
            self.assertEqual(result, saved[f["name"]])
            self.assertEqual(result["uses"], 108)
            self.assertEqual(
                {tuple(e["pos"]) for e in f["stimuli"]}, {(5, 6, 0), (4, 0, 0)}
            )
            self.assertTrue(all(tr["probe"]["walkable"][t] for t in result["opens"]))
            edges = [
                e["tick"]
                for e in tr["entries"]
                if e["kind"] == "set"
                and e["pos"] == [0, 7, 0]
                and "phase=active" in e["state"]
            ]
            start = 0
            for end, stage, _ in frames:
                self.assertEqual(
                    [t - start for t in edges if start < t <= end],
                    [8, 34, 57, 82, 104, 130] if stage == 15 else [8, 33, 55],
                )
                start = end

    def test_stray_vibration(self):
        saved = v.c.read(v.HERE / "stray.json")
        for i in range(6):
            f, _, tr = self.load("stray", i)
            row = saved[f["name"]]
            self.assertEqual({tuple(e["pos"]) for e in f["stimuli"]}, {(0, 7, 3)})
            self.assertTrue(row["events_equal"] and row["masks_equal"])
            wool = f["name"].endswith("white_wool")
            self.assertEqual(row["java"]["door_writes"], 0 if wool else 26)
            self.assertEqual(
                row["java"]["sensor_activations"], [] if wool else [3, 123]
            )
            self.assertEqual(row["java"]["events"], len(tr["entries"]))
            # closed_grid covers the outside switch too. It is on at the first
            # endpoint, even if wool kept the entire door layer unchanged.
            for i, e in enumerate(row["java"]["endpoints"]):
                self.assertEqual(e["closed_grid"], wool and i == 1)
                self.assertEqual(e["clear"], [] if wool else [[1, 5]])

    def test_corner_targets(self):
        import corner as c

        closed, opened = c.grids(v.build, v.lever)
        c.check_targets(closed, opened)
        for x, y in v.PANEL:
            with self.assertRaisesRegex(ValueError, "aperture"):
                c.check_targets(closed, opened | {(x, y + 1, 0): v.STONE})
        for x, y in v.RING:
            with self.assertRaisesRegex(ValueError, "frame"):
                c.check_targets(closed, opened | {(x, y + 1, 0): "minecraft:glass"})

    def test_corner_replay(self):
        import corner_search as s

        report = v.c.read(v.HERE / "corner_search.json")
        jobs = [
            s.replay(closing=cl, extra=n)
            for cl in (s.c.CLOSE, s.c.SHORT)
            for n in (0, 24)
        ]
        self.assertEqual(s.batch(jobs), report["controls"])
        self.assertEqual(
            s.batch([s.shorter(9, 10, 7, 6)])[0]["clicks"], [1, 2, 4, 6, 11, 12]
        )
        self.assertEqual(s.batch([s.shorter(9, 10, 7, 4)])[0]["status"], "miss")

    def test_interlock_search(self):
        import interlock_search as s

        report = v.c.read(v.HERE / "interlock_search.json")
        self.assertEqual(report["copy"]["matched"], [[9], [10]])
        self.assertIn([18, 16, 6], report["regular"]["matched"])
        self.assertTrue(
            all(
                not report[m + "_remove"]["matched"]
                for m in ("flight", "interlock", "stagger")
            )
        )
        self.assertEqual(len(report["control"]["matched"]), 4)
        jobs = [d for kind, key, d in s.jobs() if kind == "control"]
        self.assertTrue(all(r.get("checked") == 6 for r in s.batch(jobs)))
        for row in report.values():
            self.assertEqual(
                row["attempts"],
                len(row["matched"]) + row["mismatch"] + len(row["escaped"]),
            )

    def test_floor_relay_vanilla(self):
        import flight
        import stagger
        import landing

        for mode, grade, n, count in [
            ("interlock", None, 18, 4),
            ("flight", flight.grade, 16, 4),
            ("stagger", stagger.grade, 10, 4),
            ("landing", landing.grade, 10, 8),
        ]:
            report = v.c.read(v.HERE / (mode + ".json"))
            self.assertEqual(len(report), count)
            for i in range(count):
                f, frames, tr = self.load(mode, i)
                row = (
                    grade(f, frames, tr, v.score)
                    if grade
                    else v.score(f, frames, tr, floor_offset=1)
                )
                self.assertEqual(row, report[f["name"]])
                self.assertFalse(any(tr["probe"]["entities"]))
                self.assertTrue(all(t in tr["probe"]["flips"] for t, _, _ in frames))
                self.assertTrue(all(tr["probe"]["walkable"][t] for t in row["opens"]))
                depth = 3 if mode == "landing" else 0
                x = 2 if mode == "interlock" else 4
                active = [e for e in f["stimuli"] if e["pos"][2] == depth]
                self.assertEqual(len(active), 3 * n)
                self.assertEqual(
                    len({tuple(e["pos"]) for e in active}),
                    3 if mode == "interlock" else 2,
                )
                floor = [e["tick"] for e in active if e["pos"] == [x, 1, depth]]
                events = [
                    (e["tick"], "powered=true" in e["state"])
                    for e in tr["entries"]
                    if e["kind"] == "set" and e["pos"] == [x + 4, 1, depth]
                ]
                self.assertEqual(
                    events,
                    [
                        (t + dt, on)
                        for t in floor
                        for dt, on in ((15, True), (17, False))
                    ],
                )
                if mode == "landing":
                    self.assertEqual(row["wall_cells"], 72)
                    self.assertEqual(row["disturbances"], 6)
                    self.assertEqual(len(active) + 6, row["uses"])

    def test_hallway_rejects_transient_writes(self):
        import landing

        f, frames, tr = self.load("landing", 4)
        t = next(e["tick"] for e in f["stimuli"] if tuple(e["pos"]) == landing.NOISE)
        for pos, expect in [
            ([4, 3, 3], "reaction during rest"),
            ([3, 3, 0], "wall write"),
        ]:
            tampered = dict(tr)
            entries = tr["entries"] + [
                dict(
                    kind="set",
                    tick=t,
                    pos=pos,
                    state=frames[0][2].get(tuple(pos), v.AIR),
                )
            ]
            tampered["entries"] = sorted(entries, key=lambda e: e["tick"])
            with self.assertRaisesRegex(ValueError, expect):
                landing.grade(f, frames, tampered, v.score)

    def test_ceiling_timing(self):
        import ceiling_search as search
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as root:
            results = search.search(v.Path(root) / "STOP")
        self.assertEqual(results, v.c.read(v.HERE / "ceiling_search.json"))
        for name, row in results.items():
            self.assertEqual(row["control"]["passed"], [[]])
            self.assertEqual(row["remove"]["passed"], [])
            if name.startswith("canopy"):
                self.assertEqual(row["open"]["passed"], [[55]])

    def test_ceiling_java(self):
        for mode, count, clicks in (("roofline", 4, 24), ("canopy", 8, 22)):
            report = v.c.read(v.HERE / (mode + ".json"))
            self.assertEqual(len(report), count)
            for i in range(count):
                f, frames, tr = self.load(mode, i)
                row = v.score(f, frames, tr, floor_offset=1)
                self.assertEqual(row, report[f["name"]])
                self.assertEqual(row["uses"], 3 * clicks)
                self.assertEqual(len({tuple(e["pos"]) for e in f["stimuli"]}), 4)
                self.assertEqual(len({e["tick"] for e in f["stimuli"]}), 3 * clicks)
                self.assertEqual(len(row["opens"]), 3)
                self.assertFalse(any(tr["probe"]["entities"]))
                self.assertTrue(all(tr["probe"]["walkable"][t] for t in row["opens"]))
                self.assertTrue(all(t in tr["probe"]["flips"] for t, _, _ in frames))
                if mode == "canopy":
                    switches = {(3, 8, 0), (6, 0, 0)}
                    outside = [p for p in f["blocks"] if p[1] not in range(1, 8)]
                    self.assertEqual({tuple(p[:3]) for p in outside}, switches)
                    for e in tr["entries"]:
                        if e["kind"] != "set":
                            continue
                        x, y, z = e["pos"]
                        if 0 <= x < 7 and 1 <= y <= 7 and z == 0:
                            continue
                        self.assertIn((x, y, z), switches)
                        self.assertTrue(e["state"].startswith("minecraft:lever["))
                    self.assertEqual(
                        sum(e["pos"] == [3, 8, 0] for e in f["stimuli"]), 6
                    )

    def test_corner_java(self):
        for mode, n, close in [("corner", 28, 53), ("cornerfast", 26, 14)]:
            report = v.c.read(v.HERE / (mode + ".json"))
            for i in range(4):
                f, frames, tr = self.load(mode, i)
                row = v.score(f, frames, tr)
                self.assertEqual(row, report[f["name"]])
                self.assertEqual(row["uses"], n * 3)
                self.assertEqual(len({e["tick"] for e in f["stimuli"]}), n * 3)
                self.assertEqual(len({tuple(e["pos"]) for e in f["stimuli"]}), 5)
                self.assertEqual(len(f["blocks"]), 47)
                self.assertEqual([p[:3] for p in f["blocks"] if p[1] == 0], [[6, 0, 0]])
                writes = [e for e in tr["entries"] if e["kind"] == "set"]
                self.assertEqual(
                    {tuple(e["pos"]) for e in writes if e["pos"][1] == 0}, {(6, 0, 0)}
                )
                self.assertTrue(
                    all(
                        e["state"].startswith("minecraft:lever[")
                        for e in writes
                        if e["pos"][1] == 0
                    )
                )
                last = 0
                for t, stage, _ in frames:
                    finish = max(e["tick"] for e in writes if last < e["tick"] <= t)
                    self.assertEqual(finish - last, 91 if stage == 15 else close)
                    self.assertTrue(
                        all(k in tr["probe"]["flips"] for k in range(finish, t + 1))
                    )
                    if stage == 15:
                        self.assertTrue(
                            all(
                                tr["probe"]["walkable"][k] for k in range(finish, t + 1)
                            )
                        )
                    last = t

    def test_roof_copy_cycles(self):
        import crossfeed as cf

        op, cl = cf.three_way()
        self.assertEqual(op[cf.T], [t + 2 for t in op[cf.X]])
        self.assertEqual(op[cf.A], [t + 10 for t in op[cf.T]])
        self.assertEqual(cl[cf.T], [t + 10 for t in cl[cf.A]])
        self.assertEqual(cl[cf.X], [t + 2 for t in cl[cf.T]])
        self.assertEqual(cf.delayed()[1][cf.T], [10])
        report = v.c.read(v.HERE / "roofcopy.json")
        self.assertEqual(len(report), 8)
        for i in range(8):
            f, frames, tr = self.load("roofcopy", i)
            r = v.score(f, frames, tr, floor_offset=0)
            self.assertEqual(r, report[f["name"]])
            self.assertEqual(r["uses"], 108)
            self.assertEqual(len(set(e["tick"] for e in f["stimuli"])), 108)
            self.assertTrue(all(tr["probe"]["walkable"][t] for t in r["opens"]))
        r = v.c.read(v.HERE / "floorcopy_search.json")
        self.assertIn([0, 0, 2], r["roof"]["matched"])

    def test_floor_copy_cycles(self):
        import crossfeed as cf

        op, cl = cf.delayed()
        self.assertEqual(op[cf.A], [t + 12 for t in op[cf.X]])
        self.assertEqual(cl[cf.X], [t + 12 for t in cl[cf.A]])
        report = v.c.read(v.HERE / "floorcopy.json")
        self.assertEqual(len(report), 8)
        for i in range(8):
            f, frames, tr = self.load("floorcopy", i)
            r = v.score(f, frames, tr, floor_offset=0)
            self.assertEqual(r, report[f["name"]])
            self.assertEqual(r["uses"], 96)
            self.assertEqual(len(set(e["tick"] for e in f["stimuli"])), 96)
            self.assertTrue(all(tr["probe"]["walkable"][t] for t in r["opens"]))
        r = v.c.read(v.HERE / "floorcopy_search.json")
        self.assertIn([12, 82, 90], r["opening"]["matched"])
        self.assertIn([False, 7], r["closing"]["matched"])
        self.assertEqual(
            sorted(r["cycle"]["matched"]), [[0, 24], [0, 48], [1, 24], [1, 48]]
        )

    def test_crossfeed_java(self):
        total = 0
        for mode, count in (("crossfeed", 8), ("crossfeedsolid", 4)):
            report = v.c.read(v.HERE / (mode + ".json"))
            self.assertEqual(len(report), count)
            for i in range(count):
                f, frames, tr = self.load(mode, i)
                row = v.score(f, frames, tr, floor_offset=0)
                self.assertEqual(row, report[f["name"]])
                total += row["events"]
                self.assertEqual(f["size"], [7, 8, 1])
                self.assertEqual(len({tuple(e["pos"]) for e in f["stimuli"]}), 4)
                self.assertEqual(len({e["tick"] for e in f["stimuli"]}), 90)
                self.assertEqual([r[:3] for r in f["blocks"] if r[1] == 7], [[3, 7, 0]])
                self.assertEqual(
                    [
                        e["tick"]
                        for e in tr["entries"]
                        if e["kind"] == "set"
                        and e["pos"] == [3, 3, 0]
                        and e["state"] == v.AIR
                        and e["tick"] <= frames[0][0]
                    ],
                    [79],
                )
                self.assertTrue(all(tr["probe"]["walkable"][t] for t in row["opens"]))
                if mode == "crossfeedsolid":
                    self.assertIn([1, 6, 0, v.STONE], f["blocks"])
        self.assertEqual(total, 269004)

    def test_crossfeed_rejects_shifted_window_and_obstruction(self):
        f, frames, tr = self.load("crossfeedsolid")
        with self.assertRaises(ValueError):
            v.score(f, frames, tr, floor_offset=1)
        frames[0][2][3, 3, 0] = v.STONE
        with self.assertRaises(ValueError):
            v.score(f, frames, tr, floor_offset=0)

    def test_crossfeed_screen(self):
        import crossfeed_search as s

        r = v.c.read(v.HERE / "crossfeed_search.json")
        self.assertEqual(len(r["floor"]), 60)
        for wide, layout in enumerate(r["layouts"]):
            tests = layout["tests"]
            self.assertEqual(len(tests), 234)
            self.assertEqual(sum(t[0] == "cut" for t in tests), 94)
            self.assertFalse(any(t[0] == "cut" and t[-1] == "matched" for t in tests))
            self.assertEqual(
                sum(t[0] == "ceiling" and t[-1] == "matched" for t in tests),
                [78, 38][wide],
            )
            self.assertIn(["stone", 1, 6, "mismatch" if wide else "matched"], tests)
            d = s.trial(wide)
            self.assertEqual(d["bounds"], [7, 8])
            self.assertEqual(sum(d["durations"]), 240)
            self.assertEqual(sum(map(len, d["steps"])), 30)

    def test_shuttle_java(self):
        report = v.c.read(v.HERE / "shuttle.json")
        for i in range(4):
            f, frames, tr = self.load("shuttle", i)
            self.assertEqual(f["size"], [7, 7, 1])
            self.assertEqual(len(f["blocks"]), 46)
            self.assertEqual(len({tuple(e["pos"]) for e in f["stimuli"]}), 5)
            self.assertEqual(len({e["tick"] for e in f["stimuli"]}), 84)
            self.assertEqual(v.score(f, frames, tr), report[f["name"]])
            last = 0
            for t, stage, target in frames:
                opened = stage == 15
                writes = [
                    e
                    for e in tr["entries"]
                    if e["kind"] == "set" and last < e["tick"] <= t
                ]
                self.assertEqual(len(target), 39 if opened else 46)
                self.assertEqual(
                    [
                        e["tick"] - last
                        for e in writes
                        if "sensor_phase=active" in e["state"]
                    ],
                    [7, 36, 77, 106] if opened else [4],
                )
                self.assertEqual(
                    max(e["tick"] for e in writes) - last, 126 if opened else 24
                )
                end = max(e["tick"] for e in writes if e["pos"] != [6, 0, 0])
                self.assertEqual(end - last, 111 if opened else 14)
                self.assertIn(t, tr["probe"]["flips"])
                if opened:
                    self.assertTrue(
                        all(tr["probe"]["walkable"][k] for k in range(end, t + 1))
                    )
                last = t

    def test_shuttle_controls(self):
        import shuttle_search as s

        report = v.c.read(v.HERE / "shuttle_search.json")
        self.assertEqual(
            s.batch([s.replay(extra=n) for n in (0, 24)]), report["controls"]
        )
        self.assertEqual(len(list(s.cuts())), 46)
        self.assertFalse(report["cuts"]["matched"])
        self.assertEqual(len(list(s.vary())), 219)
        self.assertEqual(len(report["timing"]["matched"]), 101)
        no_sensor = s.replay()
        for g in no_sensor["states"]:
            for e in g:
                if e[:2] == [6, 0]:
                    e[2] = v.STONE
        row = s.batch([no_sensor])[0]
        self.assertEqual(row["status"], "mismatch")
        self.assertEqual(row["stage"], no_sensor["checkpoints"][0])

    def test_shuttle_linked(self):
        import shuttle_search as s

        report = v.c.read(v.HERE / "shuttle_search.json")["routes"]
        op, cl = report["BE_open"]["clicks"], report["BE_close"]["clicks"]
        self.assertEqual((op, cl), ([34, 92, 97], [22]))
        trials = [s.linked(order, op, cl, n) for order in ("BE", "EB") for n in (0, 24)]
        self.assertEqual(s.batch(trials), report["replays"])
        self.assertTrue(all(row["checked"] == 6 for row in report["replays"]))
        with self.assertRaisesRegex(ValueError, "coincident"):
            s.linked("BE", [33, 92, 97], cl)

    def test_perimeter_java(self):
        import perimeter as p

        report = v.c.read(v.HERE / "perimeter.json")
        self.assertEqual(len(report), 20)
        for i in range(20):
            f, frames, tr = self.load("perimeter", i)
            row = p.grade(f, frames, tr)
            self.assertEqual(row, report[f["name"]])
            self.assertFalse(any(tr["probe"]["walkable"]))
            negative = "_equal_" in f["name"]
            remote = "_remote_" in f["name"]
            self.assertEqual(len(row["samples"]), 6)
            for j, sample in enumerate(row["samples"]):
                self.assertEqual(sample["reset"], bool(j % 2))
                self.assertEqual(sample["clear"], 0 if j % 2 else 7 if negative else 8)
                self.assertEqual(
                    sample["frame"], 4 if j % 2 else 11 if negative else 12
                )
                self.assertEqual(
                    sample["last"], 17 if negative else 24 if remote else 23
                )
                self.assertEqual(sample["repeater"], [2] if remote else [])
                self.assertEqual(
                    sample["floor"],
                    [9, 14] if negative else [10, 15, 20] if remote else [9, 14, 19],
                )

    def test_perimeter_rejects_center_and_extra_click(self):
        import perimeter as p

        f, frames, tr = self.load("perimeter")
        e = next(
            e
            for e in tr["entries"]
            if e["kind"] == "set" and e["state"] == "minecraft:air"
        )
        e["pos"] = [3, 3, 0]
        with self.assertRaisesRegex(ValueError, "center"):
            p.grade(f, frames, tr)
        f["stimuli"].append(dict(tick=2, pos=[3, 7, 0], action="use"))
        with self.assertRaisesRegex(ValueError, "single input"):
            p.grade(f, frames, tr)

    def test_perimeter_receiver_pairs(self):
        import perimeter_search as s

        rows = v.c.read(v.HERE / "perimeter_search.json")
        self.assertEqual(len(rows), 50)
        self.assertEqual(sum(r["matched"] for r in rows), 12)
        jobs = [s.trial(r["west"], r["east"], r["delay"]) for r in rows]
        for r, result in zip(rows, s.batch(jobs), strict=True):
            self.assertEqual(r["matched"], result.get("checked") == 6)
            self.assertEqual(
                r["differences"], [p[:2] for p, _, _ in result.get("diff", [])]
            )
            if r["matched"]:
                self.assertEqual([r["west"], r["east"]].count("lamp"), 1)

    def test_pocket_search(self):
        import pocket as p

        count, opened, path = p.search()
        self.assertEqual((count, opened, len(path)), (4056, 15, 28))
        self.assertEqual(p.search(False), (161, None, ()))
        s = p.start()
        for i, move in enumerate(path, 1):
            s = p.step(s, move)
            self.assertIsNotNone(s)
            if i == opened:
                self.assertTrue(p.clear(s))
        self.assertEqual(s, p.start())

    def test_pocket_java(self):
        import pocket as p

        report = v.c.read(v.HERE / "pocket.json")
        for i in range(4):
            f, frames, tr = self.load("pocket", i)
            row = p.grade(f, frames, tr)
            self.assertEqual(row, report[f["name"]])
            self.assertEqual(f["size"], [7, 8, 3])
            self.assertEqual(row["uses"], 114)
            self.assertEqual(len({tuple(e["pos"]) for e in f["stimuli"]}), 7)
            self.assertEqual(row["stages"], 90)
            self.assertTrue(all(t in tr["probe"]["flips"] for t, _, _ in frames))
            self.assertTrue(all(tr["probe"]["walkable"][t] for t in row["opens"]))
            self.assertFalse(any(tr["probe"]["walkable"][t] for t in row["resets"]))
            frames[15][2][3, 3, 2] = v.STONE
            with self.assertRaisesRegex(ValueError, "differs"):
                p.grade(f, frames, tr)

    def test_glide_java(self):
        import glide

        report = v.c.read(v.HERE / "glide.json")
        self.assertEqual(len(report), 4)
        for i in range(4):
            f, frames, tr = self.load("glide", i)
            row = glide.grade(f, frames, tr)
            self.assertEqual(row, report[f["name"]])
            self.assertEqual(f["size"], [7, 9, 1])
            self.assertEqual(row["stages"], 78)
            self.assertEqual(row["uses"], 114)
            self.assertEqual(len({tuple(e["pos"]) for e in f["stimuli"]}), 5)
            self.assertTrue(all(t in tr["probe"]["flips"] for t, _, _ in frames))
            self.assertTrue(all(tr["probe"]["walkable"][t] for t in row["opens"]))
            self.assertFalse(any(tr["probe"]["walkable"][t] for t in row["resets"]))
            # Each center pull follows the release of the floor lever by eight ticks.
            delay = f["ticks"] // 99
            for cycle in range(3):
                t = (cycle * 33 + 14) * delay + 1
                self.assertEqual(
                    [e["pos"] for e in f["stimuli"] if t <= e["tick"] <= t + 10],
                    [[4, 1, 0]],
                )
                writes = [
                    (e["tick"] - t, e["pos"], e["state"])
                    for e in tr["entries"]
                    if e["kind"] == "set" and t <= e["tick"] <= t + 10
                ]
                self.assertIn((6, [3, 2, 0], glide.rim.piston("up", True)), writes)
                self.assertIn((8, [3, 4, 0], v.AIR), writes)
                self.assertIn((10, [3, 3, 0], v.STONE), writes)
            # A false frame and an out-of-plane write must each fail.
            target = next(g for t, o, g in frames if o)
            target[3, 4, 0] = v.STONE
            with self.assertRaisesRegex(ValueError, "differs"):
                glide.grade(f, frames, tr)
            del target[3, 4, 0]
            tr["entries"].insert(
                0, dict(tick=1, kind="set", pos=[3, 4, 1], state=v.STONE)
            )
            with self.assertRaisesRegex(ValueError, "outside box"):
                glide.grade(f, frames, tr)

    def test_cascade_and_twin_java(self):
        import cascade
        import glide

        for mode, count, clicks, stages in (("cascade", 3, 46, 9), ("twin", 2, 40, 7)):
            report = v.c.read(v.HERE / f"{mode}.json")
            self.assertEqual(len(report), 4)
            for i in range(4):
                f, frames, tr = self.load(mode, i)
                row = glide.grade(f, frames, tr)
                self.assertEqual(row, report[f["name"]])
                self.assertEqual(f["size"], [7, 9, 1])
                self.assertEqual(row["uses"], 3 * clicks)
                self.assertEqual(row["stages"], 3 * stages)
                self.assertEqual(len({tuple(e["pos"]) for e in f["stimuli"]}), count)
                self.assertEqual(len({e["tick"] for e in f["stimuli"]}), row["uses"])
                self.assertTrue(all(t in tr["probe"]["flips"] for t, _, _ in frames))
                self.assertTrue(all(tr["probe"]["walkable"][t] for t in row["opens"]))
                self.assertFalse(any(tr["probe"]["walkable"][t] for t in row["resets"]))
                self.assertFalse(any("sculk" in b for x, y, z, b in f["blocks"]))
                if mode == "twin":
                    gap = int(f["name"].split("_")[-1])
                    left = [
                        e["tick"]
                        for e in f["stimuli"]
                        if tuple(e["pos"][:2]) == cascade.LEFT
                        and e["tick"] <= row["resets"][0]
                    ]
                    edges = [
                        e["tick"]
                        for e in tr["entries"]
                        if e["kind"] == "set"
                        and e["pos"] == [1, 8, 0]
                        and e["tick"] <= row["resets"][0]
                    ]
                    self.assertEqual(len(left), 18)
                    self.assertEqual(edges, [t + 3 for t in (left[0], *left[-3:])])
                    self.assertEqual(row["opens"][0], 218 + 6 * (gap - 24))
                wrong = next(g for t, o, g in frames if o)
                wrong[3, 4, 0] = v.STONE
                with self.assertRaisesRegex(ValueError, "differs"):
                    glide.grade(f, frames, tr)

    def test_echo_clocked_search(self):
        import cascade_search as search

        rows = v.c.read(v.HERE / "cascade_search.json")
        self.assertEqual(len(rows), 18)
        self.assertEqual(sum(r["status"] == "reached" for r in rows), 8)
        # Replay one hit and one miss with the same width and horizon.
        for r in (rows[2], rows[3]):
            lead = tuple(r["lead"])
            result = search.batch([search.request(lead, r["lag"])])[0]
            self.assertEqual(dict(lead=list(lead), lag=r["lag"], **result), r)

    def test_echo_java(self):
        import cascade
        import glide

        report = v.c.read(v.HERE / "echo.json")
        self.assertEqual(len(report), 8)
        for i in range(8):
            f, frames, tr = self.load("echo", i)
            row = glide.grade(f, frames, tr)
            self.assertEqual(row, report[f["name"]])
            _, column, lag = f["name"].split("_")
            a, b = (
                (cascade.LEFT, cascade.FLOOR)
                if column == "0"
                else (cascade.FLOOR, cascade.LEFT)
            )
            for start, end in zip(row["opens"], row["resets"], strict=True):

                def times(p):
                    return [
                        e["tick"] - start
                        for e in f["stimuli"]
                        if start < e["tick"] <= end and tuple(e["pos"][:2]) == p
                    ]

                self.assertIn(len(times(a)), (5, 7))
                self.assertEqual([t + int(lag) for t in times(a)], times(b))
                self.assertTrue(tr["probe"]["walkable"][start])
                self.assertFalse(tr["probe"]["walkable"][end])
            f["stimuli"].pop()
            with self.assertRaisesRegex(ValueError, "lever drift"):
                glide.grade(f, frames, tr)

    def test_pitch_search(self):
        import pitch_search as s
        from itertools import product

        report = v.c.read(v.HERE / "pitch_search.json")
        self.assertEqual(report["first"], dict(opening=960, reset=32, matched=32))
        expected = list(
            product((s.p.SCULK, s.p.TUNED), (1,), range(4), (1, 2), (s.p.WOOL,), (0, 1))
        )
        self.assertEqual(report["hits"], [list(k) for k in expected])
        jobs = [s.trial(k, cycles=3, hold=120) for k in expected]
        for d, r in zip(jobs, s.batch(jobs), strict=True):
            self.assertEqual(s.classify(d, r), "matched")
        self.assertEqual(report["repeated"], dict(matched=32))

    def test_pitch_java(self):
        import pitch

        report = v.c.read(v.HERE / "pitch.json")
        self.assertEqual(len(report), 12)
        for i in range(12):
            f, frames, tr = self.load("pitch", i)
            row = pitch.grade(f, frames, tr)
            self.assertEqual(report[f["name"]], row)
            self.assertEqual(f["size"], [6, 9, 1])
            self.assertEqual({tuple(e["pos"]) for e in f["stimuli"]}, {pitch.K})
            self.assertEqual(row["clear"], [8, 0] * 3)
            self.assertEqual(row["uses"], 108 if i >= 8 else 48)
            self.assertEqual(len(row["activations"]), 6)
            self.assertFalse(any(tr["probe"]["walkable"]))
            self.assertTrue(all(t in tr["probe"]["flips"] for t, _, _ in frames))
            self.assertEqual(frames[0][2][1, 4, 0], v.STONE)
            del frames[0][2][1, 4, 0]
            with self.assertRaisesRegex(ValueError, "grid mismatch"):
                pitch.grade(f, frames, tr)

    def test_pitch_single_action_and_stray(self):
        import returning

        report = v.c.read(v.HERE / "pitchcontrol.json")
        self.assertEqual(len(report), 12)
        for i in range(12):
            f, _, tr = self.load("pitchcontrol", i)
            row = returning.grade(f, tr)
            result = report[f["name"]]
            self.assertTrue(result["events_equal"] and result["masks_equal"])
            self.assertEqual(result["java"], row)
            self.assertEqual(result["simulation"], row)
            self.assertTrue(row["setup"] and not row["escaped"])
            self.assertFalse(row["full_ticks"])
            _, mode, idx, _ = f["name"].split("_")
            expected = dict(click=(2, 6)[int(idx)], stray=4, shield=0)[mode]
            start, end = row["endpoints"]
            self.assertEqual(len(start["clear"]), expected)
            self.assertTrue(end["closed_grid"])
            self.assertFalse(any(tr["probe"]["walkable"]))
