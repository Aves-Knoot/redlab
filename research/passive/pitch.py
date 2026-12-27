"""Send sensor edges into the roof and side of the 6 by 9 rig."""

from itertools import product
import coupled as q
import perimeter as rim
import returning
import swap
from one_input import SCULK, TUNED
from rig import ORIGINS, c, require

WOOL = "minecraft:white_wool"
GLASS = "minecraft:glass"
LINE = "minecraft:redstone_wire[east=side,north=none,power=0,south=none,west=side]"
K = (4, 0, 0)
PROGRAMS = (
    (SCULK, q.LOW_OPEN, q.LOW_CLOSE),
    (TUNED, q.LOW_OPEN, q.LOW_CLOSE),
    (SCULK, swap.SAME, swap.SAME),
)


def grid(lever, sensor, closed):
    g = q.grid(q.h.CLOSED if closed else q.h.OPEN, lever)
    g[0, 6, 0] = g[3, 7, 0] = g[5, 6, 0] = WOOL
    g[0, 7, 0] = GLASS
    g[4, 6, 0] = rim.STONE
    g[5, 8, 0] = "minecraft:" + sensor
    g[4, 8, 0] = rim.observer("east")
    g[5, 7, 0] = rim.observer("up")
    for x in range(1, 4):
        g[x, 8, 0] = LINE
    if not closed:
        del g[3, 6, 0]
        g[1, 4, 0] = rim.STONE
    return g


def case(lever, index, site, h):
    sensor, opening, closing = PROGRAMS[index]
    initial = grid(lever, sensor, True)
    target = grid(lever, sensor, False)
    name = f"pitch_{index}_{site}_{h}"
    events = [
        dict(tick=i * h + t, pos=list(K), action="use")
        for i, pg in enumerate((opening, closing) * 3)
        for t in pg
    ]
    return dict(
        format=1,
        id=name + "@r0",
        name=name,
        transform="r0",
        levels=c.STAGES,
        size=[6, 9, 1],
        origin=ORIGINS[site],
        margin=3,
        settle=1,
        ticks=6 * h,
        blocks=sorted([*p, b] for p, b in initial.items()),
        stimuli=events,
    ), [((i + 1) * h, i % 2 == 0, target if i % 2 == 0 else initial) for i in range(6)]


def cases(lever):
    for key in product(range(3), range(2), (120, 156)):
        yield case(lever, *key)


def controls(lever):
    for sensor, site, mode in product(range(2), range(2), ("click", "stray", "shield")):
        f, _ = case(lever, sensor, site, 120)
        name = f"pitch_{mode}_{sensor}_{site}"
        pos = K
        if mode != "click":
            pos = (5, 8, 3)
            f["size"] = [6, 9, 5]
            f["blocks"].extend(
                [[*pos, lever("wall", "north", False)], [5, 8, 4, rim.STONE]]
            )
            if mode == "shield":
                f["blocks"].append([5, 8, 1, WOOL])
            f["blocks"].sort()
        f.update(
            name=name,
            id=name + "@r0",
            ticks=240,
            stimuli=[dict(tick=t, pos=list(pos), action="use") for t in (1, 121)],
        )
        yield f, []


def grade(f, frames, tr):
    report = returning.grade(f, tr, 6)
    require(
        report["setup"] and not report["escaped"] and not report["full_ticks"],
        "bad bounds or unexpected opening",
    )
    g = {tuple(b[:3]): b[3] for b in tr["initial"]}
    it = iter(e for e in tr["entries"] if e["kind"] == "set")
    e = next(it, None)
    activations = []
    for (t, partial, goal), row in zip(frames, report["endpoints"], strict=True):
        while e and e["tick"] <= t:
            p = tuple(e["pos"])
            if e["state"] == "minecraft:air":
                g.pop(p, None)
            else:
                g[p] = e["state"]
                if p == (5, 8, 0) and "phase=active" in g[p]:
                    activations.append(e["tick"])
            e = next(it, None)
        require(g == goal, "grid mismatch")
        require(
            (len(row["clear"]), row["frame"], row["closed_grid"])
            == ((8, 11, False) if partial else (0, 3, True)),
            "endpoint",
        )
    require(e is None and len(frames) == 6, "incomplete replay")
    return dict(
        events=report["events"],
        uses=len(f["stimuli"]),
        activations=activations,
        clear=[len(r["clear"]) for r in report["endpoints"]],
        last=[r["last_write"] for r in report["endpoints"]],
    )
