"""Independent read-only audit of the generated two-column door captures."""
import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
# Explicit independent expectations, listed bottom to top at each aperture.
PANELS = {
    2: (("slime_block", "smooth_stone"), ("honey_block", "smooth_stone")),
    3: (("smooth_stone", "slime_block", "smooth_stone"),
        ("smooth_stone", "honey_block", "smooth_stone")),
}
OCCUPIED = {2: 18, 3: 28}
CHECKS = {2: 802, 3: 1146}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def position(x, y, transform):
    if transform.startswith("m"):
        x = 5 - x
    return {"r0": (x, y, 0), "r90": (0, y, x), "r180": (5-x, y, 0),
            "r270": (0, y, 5-x)}[transform.removeprefix("m")]


def audit(trace, transform, interval, height, air_build=False):
    """Measure the start of the final uninterrupted hold at every half-cycle."""
    grid = {tuple(b[:3]): b[3] for b in trace["initial"]}
    changes = iter(e for e in trace["entries"] if e["kind"] == "set")
    change = next(changes, None)
    latencies = [Counter(), Counter()]
    air = "minecraft:air"
    closed = {position(x, y, transform): "minecraft:" + name
              for x, column in enumerate(PANELS[height], 2)
              for y, name in enumerate(column, 1)}
    require(trace["ticks"] == 44 + 24 * interval, "Wrong duration")
    for tick in range(1, trace["ticks"] + 1):
        while change is not None and change["tick"] == tick:
            pos = tuple(change["pos"])
            if change["state"] == air:
                grid.pop(pos, None)
            else:
                grid[pos] = change["state"]
            change = next(changes, None)
        if tick == 44:
            baseline = grid.copy()
            require(len(baseline) == (22 if air_build else OCCUPIED[height]) and not baseline.keys() & closed.keys(), "Bad initial state")
        if tick <= 44:
            continue
        half, offset = divmod(tick - 45, interval)
        if offset == 0:
            hold = None
        opening = bool(half % 2)
        good = all(grid.get(p, air) == (air if opening else block) for p, block in closed.items())
        if not good:
            hold = None
        elif hold is None:
            hold = offset + 1
        if offset + 1 == interval:
            require(hold is not None, f"Failed to settle at {tick}")
            latencies[opening][hold] += 1
            if opening:
                require(grid == baseline, f"Incomplete reset at {tick}")
    require(change is None, "Unordered changes")
    return latencies


def check(interval, height, air_build=False):
    require(not air_build or height == 3, "Use --air only for height three")
    prefix = "air" if air_build else "paired"
    build = ROOT / "discoveries" / f"paired-2x{height}"
    if air_build:
        build = build / "air"
    close, opening = Counter(), Counter()
    events = checks = 0
    with ZipFile(ROOT / "evidence" / f"{prefix}-2x{height}-{interval}.zip") as bundle:
        for name, digest in json.loads(bundle.read("sha256.json")).items():
            require(sha256(bundle.read(name)).hexdigest() == digest, f"Hash mismatch for {name}")
        require(bundle.read("build.schem") == (build / "build.schem").read_bytes(), "Different build")
        require(json.loads(bundle.read("protocol.json")) ==
                json.loads((build / f"interval-{interval}.json").read_bytes()), "Different protocol")
        rows = json.loads(bundle.read("results.json"))
        expected = {(xyz, mirror + rotation) for xyz in ((0, 100, 0), (15, 100, -1))
                    for mirror in ("", "m") for rotation in ("r0", "r90", "r180", "r270")}
        for row in rows:
            name = row["fixture"]
            transform = name.split("@")[1]
            expected.remove((tuple(row["origin"]), transform))
            require(row["status"] == "valid_for_test" and row["divergence"] is None, name)
            real, sim = [json.loads(bundle.read(f"{source}/{name}.json"))
                         for source in ("vanilla", "engine")]
            require(real["origin"] == sim["origin"] == row["origin"]
                    and real["fixture"] == sim["fixture"] == name
                    and real["source"] == "vanilla" and real["mc_version"] == "26.3", name)
            require(sorted(real["initial"]) == sorted(sim["initial"])
                    and real["entries"] == sim["entries"], name)
            require(row["engine"] == row["vanilla"]
                    and row["vanilla"]["matched"] == row["vanilla"]["total"] == (1074 if air_build else CHECKS[height]), name)
            c, o = audit(real, transform, interval, height, air_build)
            close.update(c)
            opening.update(o)
            events += len(real["entries"])
            checks += row["vanilla"]["total"]
        require(not expected, "Missing cases")
        require(close == {3: 192} and opening == {1: 192}, "Timing regression")
        return dict(interval=interval, cases=len(rows), events=events, checks=checks,
                    close_ticks=dict(close), open_ticks=dict(opening))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--height", type=int, default=3, choices=tuple(PANELS))
    parser.add_argument("--air", action="store_true", help="Check the 22-block free-air door")
    args = parser.parse_args()
    print(json.dumps([check(i, args.height, args.air) for i in (8, 12)], indent=2))
