"""Route a copy of A to the ceiling using a bulb and three torches."""

import interlock
import perimeter as p
import corner
from rig import require

A, F = (4, 1), (8, 5)
PADS = {q: ((q[0], q[1] + 1), "ceiling") for q in (A, F)}


def move(program):
    return [(t, (x + 2, y)) for t, (x, y) in program if (x, y) != interlock.T]


OPEN = move(interlock.OPEN)
CLOSE = move(interlock.CLOSE)


def grids(build, lever):
    pair = interlock.grids(build, lever)
    for closed, g in zip((True, False), pair, strict=True):
        del g[*interlock.T, 0]
        g[0, 1, 0] = p.BULB if closed else p.BULB.replace("lit=false", "lit=true")
        g[-1, 0, 0] = g[-1, 7, 0] = "minecraft:glass"
        g[-1, 1, 0] = (
            f"minecraft:comparator[facing=east,mode=compare,powered={str(not closed).lower()}]"
        )
        for y in (1, 3, 5, 7):
            g[-2, y, 0] = p.STONE
        for y in (2, 4, 6):
            lit = closed if y != 4 else not closed
            g[-2, y, 0] = f"minecraft:redstone_torch[lit={str(lit).lower()}]"
        g[1, 7, 0] = g[2, 7, 0] = p.STONE
        for x in range(-2, 5):
            level = 13 - x if closed else 0
            g[x, 8, 0] = (
                f"minecraft:redstone_wire[east=side,north=none,power={level},south=none,west=side]"
            )
        if closed:
            g[0, 7, 0] = p.DROPPER.replace("false", "true")
            g[0, 5, 0] = p.piston("east", True)
            g[1, 5, 0] = "minecraft:piston_head[facing=east,short=false,type=sticky]"
    corner.check_targets(*pair)
    return tuple({(x + 2, y, z): state for (x, y, z), state in g.items()} for g in pair)


def cases(build, lever):
    for f, frames in corner.trials(*grids(build, lever), "flight", OPEN, CLOSE, 32, 9):
        f["size"] = [9, 9, 1]
        yield f, frames


def grade(f, frames, tr, score, depth=0, panel=p.STONE):
    row = score(f, frames, tr, floor_offset=1, x_offset=2, depth=depth, panel=panel)
    inputs = [e["tick"] for e in f["stimuli"] if e["pos"] == [*A, depth]]
    changes = [
        (e["tick"], "lit=true" in e["state"])
        for e in tr["entries"]
        if e["kind"] == "set" and e["pos"] == [0, 6, depth]
    ]
    require(
        len(inputs) == 12
        and changes == [(t + 9, i % 2 == 1) for i, t in enumerate(inputs)],
        "torch delay",
    )
    row["roof"] = [t for t, _ in changes]
    return row
