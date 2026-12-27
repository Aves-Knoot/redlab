"""The seven-square mechanism with one extra row containing only a test lever."""

from itertools import product
from rig import ORIGINS, require, c
import single

A, B, C, E, F = (2, 1), (0, 6), (6, 0), (5, 7), (6, 5)
OPEN = [
    (1, A),
    (2, B),
    (3, F),
    (5, F),
    (6, C),
    (12, C),
    (25, E),
    (33, A),
    (36, F),
    (39, F),
    (49, E),
    (65, C),
    (66, C),
    (74, A),
    (81, E),
    (82, F),
    (89, F),
]
CLOSE = [
    (8, F),
    (9, E),
    (36, F),
    (39, F),
    (40, F),
    (41, B),
    (42, F),
    (45, F),
    (49, A),
    (50, F),
    (51, F),
]


SHORT = [(1, F), (2, F), (4, F), (6, F), (7, A), (9, E), (10, B), (11, F), (12, F)]


def grids(build, lever):
    f, frames = single.pair(*single.single(build, lever, 0, 8), 1)

    def adapt(g, closed):
        result = {(x, y + 1, 0): b for (x, y, z), b in g.items() if x < 7}
        result[6, 6, 0] = result[6, 1, 0] = "minecraft:stone"
        result[6, 0, 0] = lever("ceiling", "east", False)
        if closed:
            del result[5, 4, 0]
            result[6, 4, 0] = result[6, 4, 0].replace("extended=true", "extended=false")
        return result

    initial = {tuple(p[:3]): p[3] for p in f["blocks"]}
    opened = next(g for t, k, g in frames if k == 15)
    closed_grid, open_grid = adapt(initial, True), adapt(opened, False)
    check_targets(closed_grid, open_grid)
    return closed_grid, open_grid


def check_targets(closed, opened):
    from rig import PANEL, RING

    require(
        all(
            closed.get((x, y + 1, 0)) == "minecraft:stone"
            and (x, y + 1, 0) not in opened
            for x, y in PANEL
        ),
        "invalid aperture target",
    )
    require(
        all(opened.get((x, y + 1, 0)) == "minecraft:stone" for x, y in RING),
        "invalid frame target",
    )


def cases(build, lever, short=False):
    initial, opened = grids(build, lever)
    yield from trials(
        initial,
        opened,
        "cornerfast" if short else "corner",
        OPEN,
        SHORT if short else CLOSE,
        16 if short else 56,
        8,
    )


def trials(initial, opened, mode, opening, closing, close_ticks, height):
    for site, extra in product(range(2), (0, 24)):
        name = mode + f"_{site}_{extra}"
        frames = []
        events = []
        base = 0
        for _ in range(3):
            for program, length, i, g in (
                (opening, 96, 15, opened),
                (closing, close_ticks, 20, initial),
            ):
                require(
                    len({t for t, p in program}) == len(program), "coincident clicks"
                )
                for t, p in program:
                    events.append(dict(tick=t + base, pos=[*p, 0], action="use"))
                base += length + extra
                frames.append((base, i, g.copy()))
        yield (
            dict(
                format=1,
                id=name + "@r0",
                name=name,
                transform="r0",
                levels=c.STAGES,
                size=[7, height, 1],
                origin=ORIGINS[site],
                margin=3,
                settle=1,
                ticks=base,
                blocks=sorted([*p, b] for p, b in initial.items()),
                stimuli=events,
            ),
            frames,
        )
