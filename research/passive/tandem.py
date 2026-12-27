"""Interleave the upper and lower strokes with simultaneous H and K changes."""

from itertools import product
import coupled as q
from rig import c, require, ORIGINS

FRONT_OPEN = [2, 3, 5, 8, 13, 16, 31, 33, 35, 37, 38, 39]
FRONT_CLOSE = [8, 13, 18, 19, 21, 27, 30, 31]
PAIR_OPEN = q.LOW_OPEN
PAIR_CLOSE = [t + 8 for t in q.LOW_CLOSE]
PROGRAM = [FRONT_OPEN, PAIR_OPEN, FRONT_CLOSE, PAIR_CLOSE]


def actions(front, pair, order):
    for tick in sorted(set(front + pair)):
        for key in order:
            if tick in (front if key == "F" else pair):
                yield tick, key


def build(lever, site, order, wait):
    name = f"tandem_{site}_{order}_{wait}"
    initial = q.grid(q.h.CLOSED, lever)
    opened = q.grid(q.h.OPEN, lever)
    events = []
    frames = []
    base = 0
    for _ in range(3):
        for a, b, stage, goal in [
            (FRONT_OPEN, PAIR_OPEN, 15, opened),
            (FRONT_CLOSE, PAIR_CLOSE, 24, initial),
        ]:
            require(not set(a) & set(b), "front overlap")
            for t, key in actions(a, b, order):
                pos = list(q.h.CONTROLS[key][:2]) + [0]
                events.append(dict(tick=base + t, pos=pos, action="use"))
            base += max(a + b) + wait - 1
            frames.append((base, stage, goal.copy()))
    return dict(
        format=1,
        id=name + "@r0",
        name=name,
        transform="r0",
        levels=c.STAGES,
        size=[6, 9, 1],
        origin=ORIGINS[site],
        margin=3,
        settle=1,
        ticks=base,
        blocks=sorted([*p, b] for p, b in initial.items()),
        stimuli=events,
    ), frames


def cases(lever):
    for site, order, wait in product(range(2), ("HKF", "KHF"), (10, 24)):
        yield build(lever, site, order, wait)
