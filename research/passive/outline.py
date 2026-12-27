"""Run the floor-to-ceiling delay around the left side of the door in one layer."""

import perimeter as p
import riser
from crossfeed import A, F

DELAYS = (1, 2, 3, 3, 1, 1)
NOTE = p.NOTE.replace("harp", "basedrum")
FLOOR = (4, 2, 0)
LAST = (3, 9, 0)


def wire(g, closed, delays=DELAYS, receiver=NOTE):
    g = g.copy()
    g[0, 6, 0] = receiver
    riser.tower(g, (-2, -1, 0), closed)
    g[-2, 7, 0] = p.STONE
    runs = [(x, -1, 0, "east") for x in (1, 0, -1)] + [
        (x, 7, 0, "west") for x in (-1, 0, 1)
    ]
    riser.repeaters(g, runs, delays, closed)
    g[2, -2, 0] = "minecraft:glass"
    for x, y, power in ((2, -1, 15), (2, 7, 15), (3, 7, 14), (4, 7, 13)):
        g[x, y, 0] = (
            f"minecraft:redstone_wire[east=side,north=none,power={power if closed else 0},south=none,west=side]"
        )
    return {(x + 2, y + 2, z): s for (x, y, z), s in g.items()}


BURST = [1, 3, 5, 7, 11, 13]


def pulse(last):
    return (
        {A: [9, 77, 129, 139, 145], F: BURST + [81, 103, last, last + 2]},
        {A: [6], F: BURST},
    )


def cases(build, lever, mode="outline"):
    if mode == "burst":
        for last in (175, 177):
            for site in (0, 1):
                for extra in (0, 32):
                    yield riser.case(
                        build,
                        lever,
                        last,
                        site,
                        extra,
                        layout=wire,
                        mode=mode,
                        offset=(2, 2),
                        size=(9, 10, 1),
                        program=pulse,
                    )
        return
    yield from riser.cases(
        build, lever, layout=wire, mode="outline", offset=(2, 2), size=(9, 10, 1)
    )


def grade(f, frames, tr, score):
    return riser.grade(f, frames, tr, score, floor=FLOOR, last=LAST)
