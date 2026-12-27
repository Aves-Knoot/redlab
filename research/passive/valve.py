"""Drive both left floor pistons with a vibration sensor in place of lever X."""

from itertools import product

import crossfeed as cf
from crossfeed import A, F, T
from rig import ORIGINS, c


def opening(last=189, width=3):
    return {
        A: [8, 81, 140, 150, 158],
        F: [1, 3, 6, 7, 10, 11, 84, 111, last, last + width],
        T: [64],
    }


CLOSE = {T: [35], A: [7], F: [2, 4, 6, 13, 16, 17]}


def grids(build, lever):
    closed, opened = cf.grids(build, lever, True)
    for grid in (closed, opened):
        del grid[0, 0, 0]
        grid[0, 1, 0] = "minecraft:" + cf.SCULK
    closed[0, 2, 0] = cf.p.piston("east")
    del closed[1, 2, 0]
    return closed, opened


def cases(build, lever):
    closed, opened = grids(build, lever)
    for last, site, extra in product((189, 194), range(2), (0, 32)):
        name = f"valve_{last}_{site}_{extra}"
        frames = []
        events = []
        base = 0
        for _ in range(3):
            for pg, h, stage, target in (
                (opening(last), 216, 15, opened),
                (CLOSE, 80, 20, closed),
            ):
                events.extend(
                    dict(tick=base + t, pos=[*q, 0], action="use")
                    for t, q in cf.clicks(pg)
                )
                base += h + extra
                frames.append((base, stage, target.copy()))
        yield (
            dict(
                format=1,
                id=name + "@r0",
                name=name,
                transform="r0",
                levels=c.STAGES,
                size=[7, 8, 1],
                origin=ORIGINS[site],
                margin=3,
                settle=1,
                ticks=base,
                blocks=sorted([*q, b] for q, b in closed.items()),
                stimuli=events,
            ),
            frames,
        )
