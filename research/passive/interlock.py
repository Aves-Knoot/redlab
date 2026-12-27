"""Use a fixed floor stop and a delayed copy of the lower lever."""

import canopy
import corner
import perimeter as p
from canopy import A, F, T

PADS = {q: canopy.PADS[q] for q in (A, F, T)}
OPEN = [(42 if q == T else t, q) for t, q in canopy.OPEN if q in PADS]
CLOSE = canopy.CLOSE


def grids(build, lever):
    pair = canopy.grids(build, lever, False)
    for g in pair:
        g[0, 1, 0] = p.DROPPER
        g[0, 2, 0] = p.observer("down")
        g[0, 3, 0] = p.piston("east")
        g[1, 2, 0] = "minecraft:obsidian"
        g[1, 1, 0] = p.observer("east")
        g[1, 0, 0] = p.observer("up")
        for x in range(2, 7):
            g[x, 0, 0] = p.observer("west")
        g[6, 1, 0] = p.observer("down")
    del pair[0][1, 3, 0]
    corner.check_targets(*pair)
    return pair


def cases(build, lever):
    yield from corner.trials(*grids(build, lever), "interlock", OPEN, CLOSE, 32, 9)
