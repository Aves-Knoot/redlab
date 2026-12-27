"""Measure one-click closing, incorrect floor storage and the failed reopening."""

from itertools import product
import crown
import perimeter as p
from rig import ORIGINS, PANEL, c, require

SWITCH = [9, 9, 3]
HOLE = {(x, y + 1, 3) for x, y in PANEL}
WALL = crown.walls(1)


def cases(build, lever):
    closed, opened = crown.narrow(build, lever)
    for echo, site in product([True, False], range(2)):
        g = {(x, y, 3): s for (x, y, z), s in opened.items()}
        g.update({q: p.STONE for q in WALL})
        g[2, 1, 3] = p.STONE
        g[0, 1, 3] = p.observer("east")
        g[6, 7, 3] = g[8, 9, 3] = g[8, 7, 3] = p.DROPPER
        g[6, 8, 3] = g[10, 9, 3] = (
            "minecraft:redstone_wire[east=side,north=none,power=0,south=none,west=side]"
        )
        g[11, 8, 3] = (
            "minecraft:redstone_wire[east=side,north=none,power=0,south=none,west=up]"
        )
        for x, dt in [(7, 2), (9, 3), (10, 3)]:
            g[x, 7, 3] = (
                f"minecraft:repeater[delay={dt},facing=east,locked=false,powered=false]"
            )
            g[x, 6, 3] = p.STONE
        g[10, 8, 3] = g[11, 7, 3] = p.STONE
        g[8, 8, 3] = p.observer("up")
        if echo:
            g[8, 6, 3] = g[9, 5, 3] = p.observer("up")
            g[9, 6, 3] = p.observer("west")
            g[8, 5, 3] = g[7, 5, 3] = p.observer("east")
        g[tuple(SWITCH)] = lever("wall", "east", False)
        # The rear staircase stays outside the 3x3 hallway and its frame.
        for x, y, z, up, side in [
            (8, 9, 2, "south", "north"),
            (8, 8, 1, "south", "east"),
            (9, 7, 1, "west", "east"),
            (10, 6, 1, "west", "north"),
            (10, 5, 0, "south", "west"),
            (9, 4, 0, "east", "west"),
            (8, 3, 0, "east", "west"),
            (7, 2, 0, "east", "west"),
            *[(i, 1, 0, "east", "west" if i > 2 else "south") for i in range(6, 1, -1)],
        ]:
            sides = dict.fromkeys(["east", "north", "south", "west"], "none")
            sides[up] = "side" if y == 9 or (y == 1 and x < 6) else "up"
            sides[side] = "side"
            g[x, y, z] = (
                "minecraft:redstone_wire[east={east},north={north},power=0,south={south},west={west}]".format(
                    **sides
                )
            )
            g[x, y - 1, z] = p.STONE
        for z, r in [(1, 4), (2, 3)]:
            g[2, 1, z] = (
                f"minecraft:repeater[delay={r},facing=north,locked=false,powered=false]"
            )
            g[2, 0, z] = p.STONE
        name = f"oneclose_{int(echo)}_{site}"
        yield (
            dict(
                format=1,
                id=name + "@r0",
                name=name,
                transform="r0",
                levels=c.STAGES,
                size=[12, 10, 7],
                origin=ORIGINS[site],
                margin=3,
                settle=1,
                ticks=134,
                blocks=sorted([*q, s] for q, s in g.items()),
                stimuli=[dict(tick=t, pos=SWITCH, action="use") for t in [1, 49]],
            ),
            (closed, echo),
        )


def grade(f, frames, tr):
    target, echo = frames
    require(
        tr["fixture"] == f["id"]
        and tr["origin"] == f["origin"]
        and tr["ticks"] == 134
        and sorted(tr["initial"]) == f["blocks"],
        "setup",
    )
    g = {tuple(q[:3]): q[3] for q in tr["initial"]}
    require(
        not HOLE.intersection(g) and all(g[q] == p.STONE for q in WALL),
        "initial hallway",
    )
    writes = [e for e in tr["entries"] if e["kind"] == "set"]
    require(
        [(e["tick"], e["pos"]) for e in writes if "minecraft:lever[" in e["state"]]
        == [(1, SWITCH), (49, SWITCH)],
        "input",
    )
    for pos, edges in [
        ([7, 5, 3], [12, 14, 70, 72] if echo else []),
        ([6, 6, 3], [8, 10, 18, 20, 66, 68]),
        ([2, 1, 2], [14, 62]),
        ([6, 1, 3], [32, 34, 80, 82]),
    ]:
        actual = [
            (e["tick"], "powered=true" in e["state"]) for e in writes if e["pos"] == pos
        ]
        require(
            actual == [(t, i % 2 == 0) for i, t in enumerate(edges)],
            f"pulse timing {pos}",
        )
    shut = None
    for e in writes:
        if shut is None and e["tick"] > 48:
            shut = g.copy()
        pos = tuple(e["pos"])
        require(
            pos not in WALL
            and all(0 <= x < b for x, b in zip(pos, f["size"], strict=True)),
            "bounds",
        )
        if e["state"] == "minecraft:air":
            g.pop(pos, None)
        else:
            g[pos] = e["state"]
    require(shut is not None and all(shut.get(q) == p.STONE for q in HOLE), "close")
    # Compare all coordinates of the seven-wide mechanism except the four changed input components.
    delta = [
        [x, y]
        for x, y in product(range(7), range(9))
        if (x, y) not in {(2, 1), (6, 7), (0, 1), (6, 8)}
        and shut.get((x, y, 3)) != target.get((x, y, 0))
    ]
    require(delta == ([] if echo else [[4, 2], [5, 2], [5, 3]]), "storage")
    remaining = sorted([x, y] for x, y, z in g.keys() & HOLE)
    require(
        remaining
        == ([[3, 3], [3, 4], [4, 4]] if echo else [[2, 4], [3, 3], [3, 4], [4, 4]])
        and all(g[q] == p.STONE for q in g.keys() & HOLE),
        "failed opening",
    )
    return dict(
        events=len(tr["entries"]),
        uses=2,
        closed_panels=9,
        storage_errors=delta,
        blocked_after_release=remaining,
    )
