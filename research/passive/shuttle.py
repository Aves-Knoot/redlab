"""Two opposing floor pistons in a seven-square external-control experiment."""

from itertools import product

import corner
from rig import ORIGINS, require, c
from settled import TUNED

A, B, E, F, X = (2, 0), (0, 5), (5, 6), (6, 4), (0, 0)
OPEN = [
    (1, B),
    (2, A),
    (3, X),
    (4, F),
    (6, F),
    (20, X),
    (25, E),
    (33, A),
    (36, F),
    (39, F),
    (49, E),
    (54, X),
    (74, A),
    (83, A),
    (91, A),
    (101, E),
    (102, F),
    (109, F),
]
CLOSE = [
    (1, F),
    (2, F),
    (4, F),
    (6, F),
    (7, A),
    (8, X),
    (9, E),
    (10, B),
    (11, F),
    (12, F),
]


def grids(build, lever):
    def adapt(grid, on):
        g = {(x, y - 1, z): b for (x, y, z), b in grid.items() if y}
        g[0, 0, 0] = lever("ceiling", "east", on)
        g[0, 1, 0] = "minecraft:obsidian"
        g[1, 0, 0] = "minecraft:glass"
        g[2, 0, 0] = lever("wall", "east", on)
        g[1, 1, 0] = "minecraft:piston[extended=false,facing=east]"
        g[6, 1, 0] = "minecraft:piston[extended=false,facing=west]"
        g[6, 0, 0] = "minecraft:" + TUNED.replace("north", "east")
        return g

    closed, opened = corner.grids(build, lever)
    return adapt(closed, True), adapt(opened, False)


def cases(build, lever):
    initial, opened = grids(build, lever)
    for site, extra in product(range(2), (0, 24)):
        name = f"shuttle_{site}_{extra}"
        frames, events = [], []
        base = 0
        for _ in range(3):
            for program, length, stage, grid in (
                (OPEN, 144, 15, opened),
                (CLOSE, 64, 20, initial),
            ):
                require(
                    len({t for t, p in program}) == len(program), "coincident clicks"
                )
                for t, p in program:
                    events.append(dict(tick=t + base, pos=[*p, 0], action="use"))
                base += length + extra
                frames.append((base, stage, grid.copy()))
        yield (
            dict(
                format=1,
                id=name + "@r0",
                name=name,
                transform="r0",
                levels=c.STAGES,
                size=[7, 7, 1],
                origin=ORIGINS[site],
                margin=3,
                settle=1,
                ticks=base,
                blocks=sorted([*p, b] for p, b in initial.items()),
                stimuli=events,
            ),
            frames,
        )
