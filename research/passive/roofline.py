"""Link the left bank and all three downward pistons with a dust line."""

import corner
from corner import A, B, C, E, F


def grids(build, lever):
    pair = corner.grids(build, lever)
    for closed, g in zip((True, False), pair, strict=True):
        del g[*E, 0]
        for x in (1, 2, 5):
            g[x, 7, 0] = "minecraft:stone"
        for x in range(6):
            level = 15 - x if closed else 0
            g[x, 8, 0] = (
                f"minecraft:redstone_wire[east=side,north=none,power={level},south=none,west=side]"
            )
    corner.check_targets(*pair)
    return pair


def link(events, times):
    return sorted(
        [(t, q) for t, q in events if q not in (B, E)] + [(t, B) for t in times]
    )


OPEN = link(corner.OPEN, (2, 49, 70))
CLOSE = link(corner.SHORT, (9,))
PADS = {q: ((q[0], q[1] + 1), "ceiling") for q in (A, B, C, F)}


def cases(build, lever):
    yield from corner.trials(*grids(build, lever), "roofline", OPEN, CLOSE, 16, 9)
