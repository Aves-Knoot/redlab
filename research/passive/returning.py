"""Measure the two individual actions even when a door only partially opens."""

from itertools import product
from pathlib import Path
from settled import layout, HOLE, RIM
from rig import ORIGINS, c, require


def grade(f, tr, intervals=2):
    require(
        "unsupported" not in tr
        and tr["fixture"] == f["id"]
        and tr["origin"] == f["origin"]
        and tr["ticks"] == f["ticks"],
        "identity",
    )
    g = {tuple(p[:3]): p[3] for p in tr["initial"]}
    initial = g.copy()
    require(
        all(g.get((x, y, 0)) == "minecraft:stone" for x, y in HOLE), "closed panels"
    )
    changes = [e for e in tr["entries"] if e["kind"] == "set"]
    require(
        [
            (e["tick"], e["pos"])
            for e in changes
            if e["state"].startswith("minecraft:lever[")
        ]
        == [(e["tick"], e["pos"]) for e in f["stimuli"]],
        "input drift",
    )
    it = iter(changes)
    e = next(it, None)
    last = 0
    escaped = False
    peak = 0
    endpoints = []
    full = []
    spacing = f["ticks"] // intervals
    for tick in range(1, f["ticks"] + 1):
        while e and e["tick"] <= tick:
            p = tuple(e["pos"])
            escaped |= any(a < 0 or a >= n for a, n in zip(p, f["size"], strict=True))
            if e["state"] == "minecraft:air":
                g.pop(p, None)
            else:
                g[p] = e["state"]
            last = tick
            e = next(it, None)
        clear = sorted([x, y] for x, y in HOLE if (x, y, 0) not in g)
        peak = max(peak, len(clear))
        if len(clear) == 9:
            full.append(tick)
        if tick % spacing == 0:
            endpoints.append(
                dict(
                    clear=clear,
                    peak=peak,
                    frame=sum(g.get((x, y, 0)) == "minecraft:stone" for x, y in RIM),
                    last_write=last,
                    closed_grid=g == initial,
                )
            )
            peak = 0
    require(e is None, "late write")
    return dict(
        setup=sorted(tr["initial"]) == f["blocks"],
        escaped=escaped,
        events=len(tr["entries"]),
        endpoints=endpoints,
        full_ticks=full,
    )


def compare(f, java, sim, intervals=2):
    probe = java["probe"]
    return dict(
        java=grade(f, java, intervals),
        simulation=grade(f, sim, intervals),
        events_equal=java["entries"] == sim["entries"],
        masks_equal=probe["powers"] == sim["powers"],
        walkable_ticks=[i for i, ok in enumerate(probe["walkable"]) if ok],
        idle=[
            t in probe["flips"]
            for t in range(
                f["ticks"] // intervals, f["ticks"] + 1, f["ticks"] // intervals
            )
        ],
    )


def cases(lever):
    report = c.read(Path(__file__).with_name("settled.json"))
    for site, index, delay in product(range(2), (0, 47, 71), (120, 240)):
        d = layout(report["archive"][index]["gene"])
        name = f"returning_{site}_{index}_{delay}"
        blocks = [[*p[:2], 0, p[-1]] for p in d["states"][0]]
        blocks.append([4, 0, 0, lever("ceiling", "east", True)])
        yield (
            dict(
                format=1,
                id=name + "@r0",
                name=name,
                transform="r0",
                levels=c.STAGES,
                size=[6, 9, 1],
                origin=ORIGINS[site],
                margin=3,
                settle=1,
                ticks=delay * 2,
                blocks=sorted(blocks),
                stimuli=[
                    dict(tick=t, pos=[4, 0, 0], action="use") for t in (1, delay + 1)
                ],
            ),
            [],
        )
