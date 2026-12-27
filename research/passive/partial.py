"""Observe one activation through tick 240. A partial opening always fails."""

from itertools import product
from one_input import trial, POS, HOLE
from rig import ORIGINS, require, c

CASES = (("F", 6, 11, 1), ("H", 5, 11, 1), ("K", 0, 6, 0), ("K", 0, 0, 0))


def cases(lever):
    for site, (key, i, j, k) in product(range(2), CASES):
        d = trial(key, i, j, k)
        name = f"partial_{site}_{key}_{i}_{j}_{k}"
        x, y = POS[key]
        blocks = [[*p[:2], 0, p[-1]] for p in d["states"][0]]
        blocks.append([x, y, 0, lever("ceiling", "east", key == "K")])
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
                ticks=240,
                blocks=sorted(blocks),
                stimuli=[dict(tick=1, pos=[x, y, 0], action="use")],
            ),
            [],
        )


def grade(f, tr):
    require(
        "unsupported" not in tr
        and tr["fixture"] == f["id"]
        and tr["ticks"] == f["ticks"]
        and tr["origin"] == f["origin"],
        "identity",
    )
    initial = {tuple(r[:3]): r[3] for r in tr["initial"]}
    g = initial.copy()
    require(
        all(g.get((x, y, 0)) == "minecraft:stone" for x, y in HOLE), "panels not closed"
    )
    changes = [e for e in tr["entries"] if e["kind"] == "set"]
    uses = [
        (e["tick"], e["pos"])
        for e in changes
        if e["state"].startswith("minecraft:lever[")
    ]
    require(uses == [(1, f["stimuli"][0]["pos"])], "lever click")
    cleared = []
    it = iter(changes)
    e = next(it, None)
    escape = []
    for tick in range(1, f["ticks"] + 1):
        while e and e["tick"] <= tick:
            p = tuple(e["pos"])
            if any(a < 0 or a >= n for a, n in zip(p, f["size"], strict=True)):
                escape.append(tick)
            if e["state"] == "minecraft:air":
                g.pop(p, None)
            else:
                g[p] = e["state"]
            e = next(it, None)
        cleared.append(sum((x, y, 0) not in g for x, y in HOLE))
    require(e is None, "late write")
    return dict(
        setup=sorted(tr["initial"]) == f["blocks"],
        events=len(tr["entries"]),
        escaped=bool(escape),
        peak=max(cleared),
        at120=cleared[119],
        at240=cleared[-1],
        full_ticks=[i + 1 for i, n in enumerate(cleared) if n == 9],
        last_write=changes[-1]["tick"],
    )


def compare(f, java, sim):
    j = grade(f, java)
    s = grade(f, sim)
    probe = java["probe"]
    return dict(
        java=j,
        simulation=s,
        events_equal=java["entries"] == sim["entries"],
        masks_equal=probe["powers"] == sim["powers"],
        walkable_ticks=[i for i, ok in enumerate(probe["walkable"]) if ok],
        idle120=120 in probe["flips"],
        idle240=240 in probe["flips"],
    )
