"""Trigger the traveling center piston from the floor piston in one plane."""

from collections import deque
from functools import lru_cache
from itertools import product

import perimeter as rim
import pocket
from rig import ORIGINS, PANEL, c, encode, require

# Positions in the mechanical model, before adding the observer row.
LEFT, LIFT, FLOOR, RIGHT, TRAVEL = (0, 2), (1, 0), (3, 0), (5, 1), (3, 1)
SWITCHES = {
    LEFT: ((0, 4), "ceiling", "east"),
    LIFT: ((0, 0), "ceiling", "east"),
    FLOOR: ((4, 0), "wall", "west"),
    RIGHT: ((6, 1), "floor", "east"),
}
TOP = (3, 7)


def start_open():
    return {
        (0, 2): "e",
        (0, 3): "e",
        (1, 0): "u",
        (3, 0): "u",
        (5, 1): "w",
        (1, 1): "u",
        (1, 2): "#",
        (1, 3): "#",
        (2, 1): "#",
        (3, 1): "#",
        (4, 1): "#",
    }


def path(start, goal):
    queue = deque([(start, ())])
    seen = {frozenset(start.items())}
    moves = [m for m in pocket.product_moves(True) if m[:2] != (0, 1)]
    while queue:
        g, steps = queue.popleft()
        if goal(g):
            return g, steps
        for move in moves:
            out = pocket.step(g, move)
            if out is None:
                continue
            key = frozenset(out.items())
            if key not in seen:
                seen.add(key)
                queue.append((out, steps + (move,)))
    raise ValueError("no mechanical path")


@lru_cache(None)
def solution():
    opened = start_open()
    closed, closing = path(
        opened, lambda g: all(g.get(q) == "#" for q in PANEL & pocket.BOUNDS)
    )
    _, opening = path(closed, lambda g: g == opened)
    require((len(opening), len(closing)) == (27, 4), "retime changed path")
    return closed, opening, closing


def grid(lever, g, shut):
    r = {
        (x, y): b
        for (x, y), b in rim.grid(shut).items()
        if (y >= 2 and x >= 4) or (y >= 4 and x >= 1)
    }
    r.update({(x, y): b for x, y, b in encode(g)})
    # The switch for the west-facing floor piston also drives the piston above.
    if g[RIGHT] == "W":
        r[6, 2] = rim.piston("west", True)
        r[5, 2] = "minecraft:piston_head[facing=west,short=false,type=sticky]"
        r[4, 2] = rim.STONE
    else:
        r[5, 2] = rim.STONE
        r.pop((4, 2), None)
    r[1, 5] = "minecraft:obsidian"
    r[0, 5] = r[0, 1] = r[5, 0] = r[6, 0] = "minecraft:glass"
    r[3, -1] = rim.observer("up")
    r[2, -1] = rim.observer("east")
    r[2, 0] = rim.observer("down")
    for base, (pos, face, direction) in SWITCHES.items():
        r[pos] = lever(face, direction, g[base].isupper())
    r[TOP] = lever("floor", "east", shut)
    return {(x, y + 1, 0): b for (x, y), b in r.items()}


def case(lever, site, delay):
    g, opening, closing = solution()
    initial = grid(lever, g, True)
    steps = (None, *opening, *closing, None)
    # Push clear of the lift before its feedback arrives. During the final
    # transfer, slide the piston west before the observer can fire it again.
    offsets = {5: (4, 3), 21: (20, 3), 22: (20, 7), 23: (20, 11), 24: (20, 6)}
    events, frames = [], []
    for cycle in range(3):
        base = cycle * len(steps) * delay
        for i, move in enumerate(steps):
            if move:
                g = pocket.step(g, move)
                require(g is not None, "invalid motion")
                if move[:2] == TRAVEL:
                    require(i in (15, 16), "unplanned observer pulse")
                    if i == 16:
                        frames.append(
                            (base + (i + 1) * delay, False, grid(lever, g, False))
                        )
                    continue
                x, y = SWITCHES[move[:2]][0]
            else:
                x, y = TOP
            index, offset = offsets.get(i, (i, 0))
            t = base + index * delay + offset + 1
            for tick in (t, t + 1) if move and move[2] == "!" else (t,):
                events.append(dict(tick=tick, pos=[x, y + 1, 0], action="use"))
            # Feedback replaces the two traveling-piston actions. Overlapping
            # motions are checked after their entire group has settled.
            if i in (4, 14, 20, 21, 22, 23):
                continue
            shut = i == len(steps) - 1
            target = grid(lever, g, shut)
            require(not shut or target == initial, "reset")
            frames.append((base + (i + 1) * delay, i == len(opening), target))
    events.sort(key=lambda e: e["tick"])
    require(len({e["tick"] for e in events}) == len(events), "overlapping clicks")
    name = f"glide_{site}_{delay}"
    return dict(
        format=1,
        id=name + "@r0",
        name=name,
        transform="r0",
        levels=c.STAGES,
        size=[7, 9, 1],
        origin=ORIGINS[site],
        margin=3,
        settle=1,
        ticks=3 * len(steps) * delay,
        blocks=sorted([*q, b] for q, b in initial.items()),
        stimuli=events,
    ), frames


def cases(lever):
    for site, delay in product(range(2), (16, 19)):
        yield case(lever, site, delay)


def grade(f, frames, tr):
    return pocket.grade(f, frames, tr, plane=0, raise_by=1)
