"""Verify the published benchmark, produced protocols and paired evidence offline."""

from hashlib import sha256
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

if __package__:
    from . import catalog, door_match
else:
    import catalog
    import door_match


class DoorBenchmarkTests(unittest.TestCase):
    def test_assets_and_metrics(self):
        for source, digest, *_ in door_match.CASES.values():
            data = (door_match.ROOT / source).read_bytes()
            self.assertEqual(sha256(data).hexdigest(), digest)
        rows = {r["id"]: r for r in catalog.read(catalog.DATABASE)}
        door = rows["nucleation-door-2x2"]
        self.assertEqual(door["scope"], "control")
        self.assertEqual((door["opening_gt"], door["closing_gt"]), (1, 3))
        self.assertEqual((door["volume"], door["block_count"]), (40, 31))
        self.assertEqual(rows["wiki-door-2x2-24"]["scope"], "control")

    def test_settle_and_stays_shut(self):
        for case in door_match.CASES:
            for hold in [False, True]:
                p = door_match.protocol(case, hold)
                self.assertEqual((p["cycles"], p["interval"]), (1, 103) if hold else (4, 10))
                for checks in [p["on"], p["off"]]:
                    self.assertEqual(len({(t, *pos) for t, pos, _ in checks}), 4 * p["interval"])
                self.assertEqual(sum(s == "moving_piston" for _, _, s in p["on"]), 8)
                self.assertTrue(all(s == "air" for _, _, s in p["off"]))
                self.assertTrue(all(s == door_match.CASES[case][-1] for t, _, s in p["on"] if t >= 3))

    def test_archived_measurements(self):
        path = Path(__file__).with_name("door") / "evidence.zip"
        with ZipFile(path) as archive:
            for case in door_match.CASES:
                for hold in [False, True]:
                    p = door_match.protocol(case, hold)
                    prefix = p["name"] + "/"
                    results = json.loads(archive.read(prefix + "results.json"))
                    self.assertEqual(len(results), 16)
                    identities = {(tuple(r["origin"]), r["fixture"].split("@")[1]) for r in results}
                    self.assertEqual(identities, {
                        (origin, flip + "r" + angle)
                        for origin in ((0, 100, 0), (15, 100, -1))
                        for flip in ("", "m")
                        for angle in ("0", "90", "180", "270")
                    })
                    for row in results:
                        self.assertIsNone(row["divergence"])
                        self.assertEqual(row["status"], "valid_for_test")
                        for backend in ("engine", "vanilla"):
                            n = 824 if hold else 320
                            self.assertEqual(row[backend], {"matched": n, "total": n, "first_failure": None})
                    # Independently compare both raw traces for the unrotated case.
                    fixture = p["name"] + "_0@r0.json"
                    a, b = [json.loads(archive.read(prefix + backend + "/" + fixture))
                            for backend in ("vanilla", "engine")]
                    self.assertEqual(a["source"], "vanilla")
                    self.assertEqual(a["mc_version"], "26.3")
                    self.assertEqual(sorted(a["initial"]), sorted(b["initial"]))
                    self.assertEqual(a["entries"], b["entries"])
                    self.check_bounds_and_aperture(a, case, hold)

    def check_bounds_and_aperture(self, trace, case, hold):
        # Independently derive the aperture from the opposing piston bases.
        occupied = {(x, y, z): state for x, y, z, state in trace["initial"]
                    if not state.startswith("minecraft:chest[")}
        self.assertEqual(len(occupied), 31 if case == "original" else 24)
        sides = sorted({x for (x, _, _), state in occupied.items()
                        if state.startswith("minecraft:sticky_piston[")})
        self.assertEqual(sides[1] - sides[0], 5)
        cells = {(x, y, 0) for x in (sides[0] + 2, sides[1] - 2) for y in (1, 2)}
        self.assertFalse(cells.intersection(occupied))
        swept = set(occupied)
        changes = {}
        for event in trace["entries"]:
            if event["kind"] == "set":
                pos = tuple(event["pos"])
                changes.setdefault(event["tick"], {})[pos] = event["state"].split("[")[0]
                if event["state"] != "minecraft:air":
                    swept.add(pos)
        self.assertEqual([max(axis) - min(axis) + 1 for axis in zip(*swept)],
                         [8 if case == "original" else 6, 5, 1])
        half = 103 if hold else 10
        self.assertEqual(trace["ticks"], 206 if hold else 80)
        for tick in range(1, trace["ticks"] + 1):
            occupied.update(changes.get(tick, {}))
            elapsed = (tick - 1) % (2 * half) + 1
            if elapsed <= 2:
                expected = "minecraft:moving_piston"
            elif elapsed <= half:
                expected = "minecraft:iron_block" if case == "original" else "minecraft:smooth_stone"
            else:
                expected = "minecraft:air"
            self.assertEqual({occupied.get(pos) for pos in cells}, {expected}, f"{case} tick {tick}")


if __name__ == "__main__":
    unittest.main()
