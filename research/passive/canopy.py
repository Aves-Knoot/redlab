"""Relay a single ceiling change to the left bank and right column."""

import corner
import perimeter as p
from corner import A, C, F

T = (3, 8)
PADS = {q: ((q[0], q[1] + 1), "ceiling") for q in (A, C, F)} | {T: ((3, 7), "floor")}
OPEN = sorted(
    [(t, q) for t, q in corner.OPEN if q in (A, F)]
    + [(6, C), (12, C), (49, T), (55, C), (56, C)]
)
CLOSE = sorted([(t, q) for t, q in corner.SHORT if q in (A, F)] + [(9, T)])


def grids(build, lever, wide=True):
    pair = corner.grids(build, lever)
    for closed, g in zip((True, False), pair, strict=True):
        g[*T, 0] = lever("floor", "east", closed)
        g[0, 7, 0] = p.DROPPER
        g[0, 6, 0] = p.observer("up")
        g[1, 7, 0] = p.observer("east")
        g[0, 4, 0] = p.piston("east")
        g[5, 7, 0] = p.observer("west")
        g[6, 7, 0] = p.STONE
        g[5, 6, 0] = p.piston("down")
        if closed:
            del g[1, 4, 0], g[1, 5, 0], g[5, 5, 0]
        if wide:
            g[0, 5, 0] = g[1, 5, 0] = p.STONE
            g[2, 7, 0] = p.piston("down", closed)
            if closed:
                g[2, 6, 0] = g[3, 6, 0]
        else:
            g[0, 5, 0] = p.piston("east")
            g[2, 7, 0] = p.observer("east")
    corner.check_targets(*pair)
    return pair


def cases(build, lever):
    for wide in (True, False):
        name = "canopy" if wide else "canopy_side"
        yield from corner.trials(*grids(build, lever, wide), name, OPEN, CLOSE, 24, 9)
