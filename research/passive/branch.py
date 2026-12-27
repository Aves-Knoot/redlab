"""Tie the floor to the pulse generator. Delay the falling edge on a parallel path."""

from itertools import product
import triplet as tr
from triplet import repeater, dust, GLASS, TRIGGER, TAIL
from perimeter import STONE
import valve

AUX = (3, 2, 3)


def circuit(g, lever, closed, aux=AUX, delay=2):
    g = tr.circuit(g, lever, closed)
    g[tr.FLOOR] = STONE
    g[TRIGGER] = lever("wall", "west", not closed)
    del g[10, 7, 0]
    g[11, 6, 0] = STONE
    g[11, 6, 1] = (
        f"minecraft:redstone_wall_torch[facing=south,lit={str(closed).lower()}]"
    )
    for z in range(2, 6):
        y = 8 - z
        g[11, y, z] = dust(
            "north",
            "south" if z < 5 else "west",
            power=(17 - z) * closed,
            up="north" if z > 2 else None,
        )
        g[11, y - 1, z] = STONE
    for x in range(4, 11):
        sides = ["east"]
        if x > 4:
            sides.append("west")
        if x <= 5:
            sides.append("north")
        g[x, 2, 5] = dust(
            *sides, power=(x + 1) * closed, up="east" if x == 10 else None
        )
        g[x, 1, 5] = STONE
    for x, d in ((4, 1), (5, delay)):
        g[x, 2, 4] = repeater("south", d, closed)
        g[x, 1, 4] = GLASS
    for x, z, power, sides in [
        (4, 3, 15, ["north", "south", "east"]),
        (4, 2, 14, ["north", "south"]),
        (5, 3, 15, ["west", "south"]),
    ]:
        if (x - 1, 2, z) == aux:
            sides.append("west")
        if (x + 1, 2, z) == aux:
            sides.append("east")
        g[x, 2, z] = dust(*sides, power=power * closed)
        g[x, 1, z] = STONE if x == 4 else GLASS
    g[4, 2, 1] = repeater("south", 1, closed)
    g[4, 1, 1] = GLASS
    g[aux] = lever("floor", "east", False)
    g[aux[0], 1, aux[2]] = GLASS
    return g


def case(
    build,
    lever,
    last,
    site,
    extra,
    aux=AUX,
    delay=2,
    times=(78, 127, 137, 143),
    cycles=3,
):
    a, b = valve.grids(build, lever)
    initial = circuit(a, lever, True, aux, delay)
    goal = circuit(b, lever, False, aux, delay)
    op = {TRIGGER: [1], aux: times, TAIL: [81, 103, last, last + 2]}
    cl = {TRIGGER: [1]}
    return tr.fixture(
        f"branch_{last}_{site}_{extra}",
        [12, 10, 6],
        initial,
        goal,
        op,
        cl,
        site,
        extra,
        cycles,
    )


def cases(build, lever):
    for key in product((173, 179), range(2), (0, 32)):
        yield case(build, lever, *key)


def grade(f, frames, trace, score):
    return tr.grade(f, frames, trace, score, branch=AUX)
