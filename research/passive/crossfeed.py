"""Combine the ceiling input and floor transfer in a seven-square mechanism."""

from itertools import product
import perimeter as p
import shuttle
from one_input import SCULK
from rig import ORIGINS, c, require

A, X, F = shuttle.A, shuttle.X, shuttle.F
T = p.INPUT
OPEN = {
    T: [2],
    A: [8, 39, 80, 89, 97],
    X: [9, 26, 60],
    F: [1, 3, 6, 7, 10, 11, 45, 49, 50, 65, 127, 135],
}
CLOSE = {T: [10], A: [7], X: [8], F: [1, 3, 5, 11, 13, 15]}


def clicks(program):
    out = sorted((t, q) for q, ts in program.items() for t in ts)
    require(len(dict(out)) == len(out), "overlapping clicks")
    return out


def grids(build, lever, wide):
    initial, goal = shuttle.grids(build, lever)
    for closed, g in [(True, initial), (False, goal)]:
        g[3, 7, 0] = lever("floor", "east", closed)
        g[0, 6, 0] = p.DROPPER
        g[0, 5, 0] = p.observer("up")
        g[1, 6, 0] = p.observer("east")
        g[0, 3, 0] = p.piston("east")
        g[5, 6, 0] = "minecraft:" + SCULK
        g[6, 5, 0] = "minecraft:glass"
        g[5, 5, 0] = p.piston("down")
        if closed:
            del g[1, 3, 0], g[5, 4, 0]
        if wide:
            g[0, 4, 0] = g[1, 4, 0] = p.STONE
            g[2, 6, 0] = p.piston("down", closed)
            if closed:
                g[2, 5, 0] = g[3, 5, 0]
        else:
            g[0, 4, 0] = p.piston("east")
            g[2, 6, 0] = p.observer("east")
            if closed:
                del g[1, 4, 0]
    return initial, goal


def delayed():
    x = [1, 32, 73, 82, 90]
    opening = {X: x, A: [t + 12 for t in x], T: [7], F: [t + 5 for t in OPEN[F]]}
    return opening, CLOSE | {X: [19]}


def three_way():
    opening, closing = delayed()
    opening[T] = [t + 2 for t in opening[X]]
    closing[T] = [t + 10 for t in closing[A]]
    return opening, closing


def cases(build, lever, mode):
    copied = mode in ("floorcopy", "roofcopy")
    if mode == "roofcopy":
        opening, closing = three_way()
        variants = (0, "solid")
    else:
        opening, closing = delayed() if copied else (OPEN, CLOSE)
        variants = ("solid",) if mode == "crossfeedsolid" else (0, 1)
    for variant, site, extra in product(
        variants, range(2), (24, 48) if copied else (0, 24)
    ):
        initial, goal = grids(build, lever, variant == 1)
        if variant == "solid":
            initial[1, 6, 0] = goal[1, 6, 0] = p.STONE
        prefix = mode if copied else "crossfeed"
        name = f"{prefix}_{variant}_{site}_{extra}"
        frames = []
        events = []
        base = 0
        for _ in range(3):
            for pg, h, stage, target in (
                (opening, 152, 15, goal),
                (closing, 88, 20, initial),
            ):
                events.extend(
                    dict(tick=base + t, pos=[*q, 0], action="use")
                    for t, q in clicks(pg)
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
                blocks=sorted([*q, b] for q, b in initial.items()),
                stimuli=events,
            ),
            frames,
        )
