"""Recover the lift and right slider from observer pulses. Share the ceiling via two torches."""

from itertools import product
import glide
import perimeter as rim
from rig import ORIGINS, c, require

LEFT, FLOOR, TOP = (0, 5), (4, 1), (3, 8)

# Each row names the resulting mechanical checkpoint in glide, then the
# local game ticks of the floor, left and ceiling clicks. No simultaneous uses.
PHASES = (
    (1, (), (), (1,)),
    (2, (), (1,), ()),
    (9, (1,), (2, 3, 6, 7), ()),
    (10, (1, 2, 5, 6), (), ()),
    (13, (11, 14), (1, 2, 5, 6, 9, 10), ()),
    (20, (1, 7, 9, 10, 17, 20, 23, 24), (34, 35, 38, 39), ()),
    (26, (2, 4, 5, 6), (1, 7), (22, 27)),
    (28, (1, 4), (), ()),
    (33, (14, 15, 30), (1,), (45,)),
)


def grids(lever, twin):
    f, frames = glide.case(lever, 0, 16)
    initial = {tuple(b[:3]): b[3] for b in f["blocks"]}
    targets = {t // 16: g for t, _, g in frames if t <= 528}
    targets[0] = initial
    for i in (0, *(p[0] for p in PHASES)):
        g = targets[i]
        # A left-bank edge reaches the lift through stone. The three
        # bottom-right observers watch the floor lever and pulse the slider.
        g[0, 2, 0] = rim.observer("up")
        g[0, 1, 0] = rim.STONE
        g[4, 0, 0] = rim.observer("up")
        g[5, 0, 0] = rim.observer("west")
        g[5, 1, 0] = rim.observer("down")
        del g[6, 1, 0], g[6, 2, 0]
        # The right slider and lower-right piston now rest retracted.
        if g[5, 2, 0] == rim.piston("west", True):
            g[5, 2, 0] = g[6, 3, 0] = rim.piston("west")
            del g[4, 2, 0], g[5, 3, 0]
            if i not in (0, 33):
                g[5, 3, 0] = g.pop((4, 3, 0))
        if twin:
            powered = i in (0, 33)
            g[0, 6, 0] = g[0, 8, 0] = rim.STONE
            g[0, 7, 0] = f"minecraft:redstone_torch[lit={str(not powered).lower()}]"
            g[1, 8, 0] = (
                f"minecraft:redstone_wall_torch[facing=east,lit={str(powered).lower()}]"
            )
            for x in range(2, 5):
                power = 17 - x if powered else 0
                g[x, 8, 0] = (
                    f"minecraft:redstone_wire[east=side,north=none,power={power},south=none,west=side]"
                )
    require(targets[0] == targets[33], "cascade reset")
    return targets


def program(twin):
    for stage, floor, left, top in PHASES:
        # The longer left stroke also toggles the ceiling. The resulting
        # right-bank pulse completes the final floor transfer on its own.
        if twin and stage in (1, 28):
            continue
        clicks = sorted(
            (t, q)
            for q, times in ((FLOOR, floor), (LEFT, left), (TOP, top))
            if not twin or q != TOP
            for t in times
        )
        require(len({t for t, q in clicks}) == len(clicks), "simultaneous uses")
        yield (28 if twin and stage == 26 else stage), clicks


def case(lever, site, gap, twin):
    targets = grids(lever, twin)
    events, frames = [], []
    base = 0
    for _ in range(3):
        for stage, clicks in program(twin):
            for t, q in clicks:
                events.append(dict(tick=base + t, pos=[*q, 0], action="use"))
            base += clicks[-1][0] + (gap if twin else 16 + gap)
            frames.append((base, stage == 28, targets[stage]))
    mode = "twin" if twin else "cascade"
    name = f"{mode}_{site}_{gap}"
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
        ticks=base,
        blocks=sorted([*q, b] for q, b in targets[0].items()),
        stimuli=events,
    ), frames


def cases(lever, twin):
    for site, gap in product(range(2), (24, 32) if twin else (6, 10)):
        yield case(lever, site, gap, twin)
