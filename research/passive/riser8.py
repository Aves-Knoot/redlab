"""A vertical observer line beside the two left pistons, starting open."""

from itertools import product
import interlock
import perimeter as p
from rig import ORIGINS, c, require

A, F = (3, 1), (7, 5)
PADS = {A: ((2, 1), "east"), F: ((7, 6), "ceiling")}
OPEN = [(1, A), (3, F), (5, F), (33, A), (36, F), (39, F), (74, A), (82, F), (89, F)]
CLOSE = [(1, F), (2, F), (4, F), (6, F), (7, A), (11, F), (12, F)]


def grids(build, lever):
    pair = []
    for closed, old in zip((True, False), interlock.grids(build, lever), strict=True):
        on = str(closed).lower()
        g = {(x + 1, y, z): s for (x, y, z), s in old.items() if x >= 2 and y < 8}
        g[3, 1, 0] = lever("wall", "east", closed)
        g[2, 1, 0] = g[0, 1, 0] = p.DROPPER.replace("false", on)
        g[1, 1, 0] = (
            f"minecraft:repeater[delay=1,facing=east,locked=false,powered={on}]"
        )
        g[1, 0, 0] = p.observer("up")
        g[2, 0, 0] = p.observer("west")
        g[2, 2, 0] = "minecraft:obsidian"
        for y in range(2, 6):
            g[0, y, 0] = p.observer("down")
        g[0, 6, 0] = f"minecraft:waxed_copper_bulb[lit={on},powered=false]"
        g[1, 6, 0] = f"minecraft:comparator[facing=west,mode=compare,powered={on}]"
        g[1, 5, 0] = p.observer("up")
        for y in (3, 4):
            g[1, y, 0] = p.piston("east")
            if not closed:
                g[2, y, 0] = p.STONE
        g[2, 5, 0] = g[2, 6, 0] = p.STONE
        g[3, 7, 0] = p.piston("down", closed)
        if closed:
            g[3, 6, 0] = g[4, 6, 0]
        for x in range(2, 6):
            east = "up" if x == 2 and not closed else "side"
            g[x, 7 if x == 2 else 8, 0] = (
                f"minecraft:redstone_wire[east={east},north=none,power={(17 - x) * int(closed)},south=none,west=side]"
            )
        pair.append(g)
    return pair


def pulses(*starts):
    return [(t + d, F) for t in starts for d in (0, 2)]


FAST_OPEN = sorted([(t, A) for t in (1, 21, 37)] + pulses(3, 25, 47))
FAST_CLOSE = sorted([(8, A)] + pulses(1, 5, 11))


def cases(build, lever, mode="riser8"):
    fast = mode == "riser8fast"
    opening, closing = (FAST_OPEN, FAST_CLOSE) if fast else (OPEN, CLOSE)
    closed, opened = grids(build, lever)
    for site, extra in product(range(2), (0, 24)):
        name = f"{mode}_{site}_{extra}"
        t = 0
        frames = []
        events = []
        for _ in range(3):
            for pg, span, k, target in (
                (closing, 40, 20, closed),
                (opening, 72 if fast else 96, 15, opened),
            ):
                events.extend(
                    dict(tick=t + when, pos=[*q, 0], action="use") for when, q in pg
                )
                t += span + extra
                frames.append((t, k, target.copy()))
        yield (
            dict(
                format=1,
                id=name + "@r0",
                name=name,
                transform="r0",
                levels=c.STAGES,
                size=[8, 9, 1],
                origin=ORIGINS[site],
                margin=3,
                settle=1,
                ticks=t,
                blocks=sorted([*q, b] for q, b in opened.items()),
                stimuli=events,
            ),
            frames,
        )


def grade(f, frames, tr, score, depth=0, panel=p.STONE):
    row = score(
        f,
        frames,
        tr,
        floor_offset=1,
        x_offset=1,
        starts_open=True,
        depth=depth,
        panel=panel,
    )
    clicks = [e["tick"] for e in f["stimuli"] if e["pos"] == [*A, depth]]
    require(len(clicks) == 12, "lower input count")
    for pos, delay in (([1, 6, depth], 11), ([7, 1, depth], 17)):
        seen = [
            (e["tick"], "powered=true" in e["state"])
            for e in tr["entries"]
            if e["kind"] == "set" and e["pos"] == pos
        ]
        expected = (
            [(t + delay, i % 2 == 0) for i, t in enumerate(clicks)]
            if delay == 11
            else [
                (t + delay + d, on) for t in clicks for d, on in ((0, True), (2, False))
            ]
        )
        require(seen == expected, "relay timing")
    return row
