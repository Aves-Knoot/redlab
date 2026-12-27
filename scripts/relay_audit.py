"""Replay the one-lever stone hallway from the paired Minecraft and engine archives."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
from zipfile import ZipFile
from plain_audit import AIR, STONE, ORIGINS, TRANSFORMS, oriented, trace, check

BUILD = Path(__file__).resolve().parents[1] / "discoveries/relay-3x3"
WARM = 900
LEVER = (0, 10, 5)
FACE = set(product(range(3, 6), range(4, 7), [0]))
BEHIND = set(product(range(3, 6), range(4, 7), range(1, 6)))
RIM = set(product((2, 6), range(4, 7), range(6))) | set(
    product(range(3, 6), (3, 7), range(6))
)
VOLUME = list(product(range(9), range(11), range(6)))


def point(p, transform):
    x, y, z = p
    if transform.startswith("m"):
        x = 8 - x
    x, z = {
        "r0": (x, z),
        "r90": (5 - z, x),
        "r180": (8 - x, 5 - z),
        "r270": (z, 8 - x),
    }[transform.removeprefix("m")]
    return x, y + 1, z


def candidate(build, protocol):
    h = protocol["interval"]
    check(h in (60, 72), "Bad cadence")
    layout = json.loads((build / "layout.json").read_bytes())
    grid = {
        (x, y, z): "minecraft:" + layout["palette"][b]
        for y, layer in enumerate(layout["layers"])
        for z, row in enumerate(layer)
        for x, b in enumerate(row)
        if b != "."
    }
    check(
        len(grid) == 188
        and grid.keys() <= set(VOLUME)
        and not (FACE | BEHIND) & grid.keys(),
        "Bad geometry",
    )
    check(all(grid.get(p) == STONE for p in RIM), "Missing frame")
    inventory = json.loads((build / "materials.json").read_bytes())
    items = Counter(
        s.partition("[")[0].replace("redstone_wire", "redstone") for s in grid.values()
    )
    check(
        items["minecraft:lever"] == 1
        and not inventory["unknown_blocks"]
        and items == {r["item"]: r["count"] for r in inventory["items"]},
        "Bad inventory",
    )
    on = [
        [t, list(p), "air" if p in BEHIND else "stone"]
        for p in VOLUME
        if p in FACE | BEHIND or p in RIM and p[2] > 0
        for t in range(h - 2, h + 1)
    ]
    off = [[h, list(p), grid.get(p, AIR)] for p in VOLUME]
    expected = dict(
        name=f"relay_hall_{h}",
        inputs=[list(LEVER)],
        cycles=4,
        interval=h,
        before=[],
        warmup=WARM,
        construct=True,
        scaffold=True,
        on=on + [[h, list(LEVER), "lever[powered=true]"]],
        off=off,
    )
    saved = json.loads((build / f"interval-{h}.json").read_bytes())
    saved.setdefault("before", [])
    check(protocol == saved == expected, "Unexpected protocol")
    return grid


def replay(base, layout, transform, interval, writes):
    def cells(points):
        return {point(p, transform) for p in points}

    aperture, approach, ring, inner = map(
        cells, (FACE, BEHIND, RIM, {p for p in RIM if p[2] > 0})
    )
    initial = {point(p, transform): oriented(s, transform) for p, s in layout.items()}
    lever = point(LEVER, transform)
    world = base.copy()
    clicks = []
    swept = set(initial)
    i = 0
    timings = Counter()
    closed = None
    for tick in range(1, WARM + 8 * interval + 1):
        while i < len(writes) and writes[i][0] == tick:
            _, p, s, phase = writes[i]
            i += 1
            if s == AIR:
                world.pop(p, None)
            else:
                world[p] = s
                if tick > WARM:
                    swept.add(p)
            if tick > WARM and p == lever:
                check(phase == "input", "Uncommanded transition")
                clicks.append((tick, s))
        if tick == WARM:
            check(world == initial, "Construction differs")
        if tick <= WARM:
            continue
        half, offset = divmod(tick - WARM - 1, interval)
        opening = half % 2 == 1
        if offset == 0:
            last_failure = {}
        check(
            approach.isdisjoint(world) and all(world.get(p) == STONE for p in inner),
            "Disturbed passage behind panel",
        )
        if opening:
            checks = dict(
                aperture=aperture.isdisjoint(world),
                frame=all(world.get(p) == STONE for p in ring),
                reset=world == initial,
            )
        else:
            checks = dict(closure=all(world.get(p) == STONE for p in aperture))
        for key, ok in checks.items():
            if not ok:
                last_failure[key] = offset + 1
        if offset + 1 < interval:
            continue
        check(all(checks.values()), "Unsettled endpoint")
        for key in checks:
            timings[key, last_failure.get(key, 0) + 1] += 1
        if not opening:
            if closed is None:
                closed = world.copy()
            check(world == closed, "Closed grids differ")
    off = initial[lever]
    check(
        clicks
        == [
            (WARM + 1 + j * interval, off if j % 2 else off.replace("false", "true"))
            for j in range(8)
        ],
        "Wrong clicks",
    )
    return (len(swept), len(closed)), timings


def setup(f, name, origin, transform, interval):
    size = [6, 12, 9] if transform.endswith(("90", "270")) else [9, 12, 6]
    check(
        f["id"] == name
        and f["name"] == name.split("@")[0]
        and f["format"] == 1
        and f["origin"] == origin
        and f["transform"] == transform
        and f["levels"] == ["state", "phase", "order"]
        and f["size"] == size
        and f["ticks"] == WARM + 8 * interval
        and f["margin"] == 3,
        "Unexpected fixture metadata",
    )
    check(
        set(f)
        == {
            "id",
            "format",
            "levels",
            "origin",
            "name",
            "transform",
            "size",
            "margin",
            "ticks",
            "blocks",
            "stimuli",
        },
        "Unexpected fixture inputs",
    )
    base = {(x, 0, z): STONE for x in range(size[0]) for z in range(size[2])}
    check(
        sorted(f["blocks"]) == sorted([*p, s] for p, s in base.items()),
        "Unknown initial blocks",
    )
    actions = f["stimuli"]
    check(
        Counter(a["action"] for a in actions[:-8])
        == {"place": 301, "destroy": 167, "use": 17}
        and [a["tick"] for a in actions[:-8]] == list(range(1, 486)),
        "Unexpected build schedule",
    )
    check(
        actions[-8:]
        == [
            dict(
                action="use",
                tick=WARM + 1 + i * interval,
                pos=list(point(LEVER, transform)),
            )
            for i in range(8)
        ],
        "Wrong lever schedule",
    )
    return base


def audit(path, build=BUILD):
    with ZipFile(path) as z:
        names = z.namelist()
        hashes = json.loads(z.read("sha256.json"))
        expected_files = {"protocol.json", "results.json", "build.schem"}
        check(
            len(set(names)) == len(names)
            and set(names) == set(hashes) | {"sha256.json", "capture-summary.txt"},
            "Invalid or duplicate archive members",
        )

        def verified(name):
            data = z.read(name)
            check(sha256(data).hexdigest() == hashes[name], f"Hash mismatch for {name}")
            expected_files.add(name)
            return data

        schematic = verified("build.schem")
        check(schematic == (build / "build.schem").read_bytes(), "Different schematic")
        protocol = json.loads(verified("protocol.json"))
        layout = candidate(build, protocol)
        interval = protocol["interval"]
        rows = json.loads(verified("results.json"))
        pending = {(i, transform) for i in range(2) for transform in TRANSFORMS}
        totals = Counter()
        times = Counter()
        for row in rows:
            name = row["fixture"]
            origin = row["origin"]
            i = ORIGINS.index(origin)
            transform = name.split("@")[-1]
            check(
                (i, transform) in pending
                and name == f"relay_hall_{interval}_{i}@{transform}",
                f"Unknown case {name}",
            )
            pending.remove((i, transform))
            check(
                row["status"] == "valid_for_test"
                and row["divergence"] is None
                and row["engine"]
                == row["vanilla"]
                == dict(first_failure=None, matched=4396, total=4396),
                f"Bad protocol result {name}",
            )
            f = json.loads(verified(f"fixtures/{name}.json"))
            base = setup(f, name, origin, transform, interval)
            pair = []
            for folder, source in (
                ("vanilla", "vanilla"),
                ("engine", "tickwright 0.1.0"),
            ):
                try:
                    data = verified(f"{folder}/{name}.json")
                    count, events, writes = trace(data, source, f, base, WARM)
                    del data
                    swept, latencies = replay(base, layout, transform, interval, writes)
                    check(swept == (197, 196), "Wrong swept or closed count")
                    check(
                        latencies
                        == Counter(
                            {
                                ("closure", 29): 4,
                                ("aperture", 48): 4,
                                ("frame", 50): 4,
                                ("reset", 50): 4,
                            }
                        ),
                        "Timing regression",
                    )
                    pair.append((count, events, writes, latencies))
                except ValueError as e:
                    raise ValueError(f"{name}, {folder}, {e}") from e
            check(pair[0] == pair[1], f"Engine and Java differ for {name}")
            totals.update(
                cases=1, cycles=4, events=count, writes=len(writes), checks=4396
            )
            times.update(latencies)
        check(
            not pending and set(hashes) == expected_files,
            "Incomplete matrix or unverified members",
        )
        capture = z.read("capture-summary.txt").decode().splitlines()
        check(
            "Minecraft 26.3" in capture and "captured 16 of 16 fixture(s)" in capture,
            "Missing capture completion",
        )
    return dict(
        interval=interval,
        build_sha256=sha256(schematic).hexdigest(),
        timing={k: {t: n} for (k, t), n in sorted(times.items())},
        open=len(layout),
        closed=swept[1],
        swept=swept[0],
        **totals,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path, nargs="+")
    parser.add_argument("--build", type=Path, default=BUILD)
    args = parser.parse_args()
    reports = [audit(p, args.build) for p in args.archives]
    check(len(set(r["interval"] for r in reports)) == len(reports), "Repeated cadence")
    print(json.dumps(reports, indent=2))
