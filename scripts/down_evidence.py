"""Reconstruct the complete double-extender cycles from the saved vanilla events."""

import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from reload import require

ROOT = Path(__file__).resolve().parents[1]
BEST = ROOT / "discoveries/down-double/best"
STONE = "minecraft:smooth_stone"


def stroke(trace, interval):
    world = {tuple(b[:3]): b[3] for b in trace["initial"]}
    by_tick = [[] for _ in range(trace["ticks"] + 1)]
    for e in trace["entries"]:
        if e["kind"] == "set":
            by_tick[e["tick"]].append((tuple(e["pos"]), e["state"]))
    require(trace["ticks"] == 120 + 24 * interval, "Truncated trial")
    last = [0] * 24
    axis = None
    for t, changes in enumerate(by_tick):
        for p, state in changes:
            if state == "minecraft:air":
                world.pop(p, None)
            else:
                world[p] = state
            if axis is not None and p[::2] == axis:
                i, offset = divmod(t - 121, interval)
                last[i] = offset + 1
        if t == 120:
            baseline = world.copy()
            require(
                len(world) == 15 and min(p[1] for p in world) == 2,
                "Bad resting assembly",
            )
            (payload,) = [p for p, state in world.items() if state == STONE]
            x, y, z = payload
            axis = (x, z)
            require(y == 3, "Unexpected starting payload")
        if t <= 120:
            continue
        edge, offset = divmod(t - 121, interval)
        if edge % 2 == 0 and offset >= 5:
            require(
                world.get((x, 1, z)) == STONE
                and sum(s == STONE for s in world.values()) == 1,
                f"No stable two-block extension at {t}",
            )
        if edge % 2 == 1 and offset >= 9:
            require(world == baseline, f"Incomplete grid reset at {t}")
    require(last == [6, 10] * 12, f"Column times {last}")


def audit(interval):
    with ZipFile(ROOT / f"evidence/down-double-{interval}.zip") as src:
        hashes = json.loads(src.read("sha256.json"))

        def read(name):
            data = src.read(name)
            require(sha256(data).hexdigest() == hashes[name], name)
            return data

        require(
            read("build.schem") == (BEST / "build.schem").read_bytes(),
            "Unexpected build",
        )
        require(
            json.loads(read("protocol.json"))
            == json.loads((BEST / f"interval-{interval}.json").read_bytes()),
            "Protocol mismatch",
        )
        matrix = json.loads(read("results.json"))
        expected = {
            (tuple(origin), mirror + rot)
            for origin in ((0, 100, 0), (15, 100, -1))
            for mirror in ("", "m")
            for rot in ("r0", "r90", "r180", "r270")
        }
        events = 0
        for row in matrix:
            name = row["fixture"] + ".json"
            fixture, java, sim = [
                json.loads(read(d + "/" + name))
                for d in ("fixtures", "vanilla", "engine")
            ]
            expected.remove((tuple(fixture["origin"]), fixture["transform"]))
            require(java["source"] == "vanilla" and java["mc_version"] == "26.3", name)
            require(
                fixture["id"] == java["fixture"] == sim["fixture"] == row["fixture"]
                and java["origin"] == sim["origin"] == fixture["origin"],
                name,
            )
            require(
                sorted(java["initial"]) == sorted(sim["initial"])
                and java["entries"] == sim["entries"],
                name,
            )
            require(
                row["engine"]
                == row["vanilla"]
                == dict(first_failure=None, matched=1332, total=1332),
                name,
            )
            stroke(java, interval)
            events += len(java["entries"])
        require(not expected, "Missing trials")
        print(interval, len(matrix), events)


if __name__ == "__main__":
    for hold in (20, 28):
        audit(hold)
