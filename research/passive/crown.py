"""Two up-facing observers share the roof with a ceiling-mounted lever."""

from itertools import product

import perimeter as p
import riser8
from riser8 import A
from rig import RING, require

F = (7, 7)
PADS = {A: riser8.PADS[A], F: ((7, 8), "ceiling")}
OPEN = [(1, A), (2, F), (20, A), (24, F), (36, A), (46, F)]
CLOSE = [(1, F), (5, F), (8, A), (11, F)]
NARROW_OPEN = sorted(OPEN + [(19, F), (29, F)])


def grids(build, lever):
    pair = riser8.grids(build, lever)
    for on, g in zip((True, False), pair, strict=True):
        g[7, 5, 0] = g[7, 8, 0] = p.STONE
        g[7, 6, 0] = g[6, 7, 0] = p.observer("up")
        g[6, 8, 0] = p.DROPPER.replace("false", str(on).lower())
        g[7, 7, 0] = lever("ceiling", "east", on)
        if on:
            g[6, 6, 0] = p.piston("down", True)
            g[6, 5, 0] = g[4, 6, 0]
    return pair


def narrow(build, lever):
    pair = []
    for on, base in zip((True, False), grids(build, lever), strict=True):
        g = {(x - 1, y, z): s for (x, y, z), s in base.items() if x > 0}
        del g[1, 6, 0]
        active = str(on).lower()
        g[0, 8, 0] = g[0, 6, 0] = p.DROPPER.replace("false", active)
        g[0, 7, 0] = p.observer("up")
        g[1, 7, 0] = p.STONE
        for x, d in ((1, 4), (5, 2)):
            g[x, 8, 0] = (
                f"minecraft:repeater[delay={d},facing=east,locked=false,powered={active}]"
            )
        for x in range(2, 5):
            g[x, 8, 0] = (
                f"minecraft:redstone_wire[east=side,north=none,power={(11 + x) * int(on)},south=none,west=side]"
            )
        pair.append(g)
    return pair


def walls(shift):
    return {(x + 1 - shift, y + 1, z) for x, y in RING for z in range(7) if z != 3}


def cases(build, lever, mode):
    shift = int(mode == "crown7")
    closed, opened = (narrow if shift else grids)(build, lever)
    opening = NARROW_OPEN if shift else OPEN
    for panel, (f, old) in product(
        (p.STONE, p.QUARTZ), riser8.cases(build, lever, "riser8fast")
    ):

        def surround(g):
            return {
                (x, y, 3): panel if state == p.STONE else state
                for (x, y, z), state in g.items()
            } | {q: panel for q in walls(shift)}

        name = f["name"].replace("riser8fast", mode + "_" + panel[10:])
        events = []
        frames = []
        start = 0
        for end, k, _ in old:
            events.extend(
                dict(tick=start + t, pos=[x - shift, y, 3], action="use")
                for t, (x, y) in (opening if k == 15 else CLOSE)
            )
            frames.append((end, k, surround(opened if k == 15 else closed)))
            start = end
        yield (
            f
            | dict(
                name=name,
                id=name + "@r0",
                size=[8 - shift, 9, 7],
                stimuli=events,
                blocks=sorted([*q, s] for q, s in surround(opened).items()),
            ),
            frames,
        )


def grade(f, frames, tr, score):
    panel = p.QUARTZ if "quartz" in f["name"] else p.STONE
    shift = 8 - f["size"][0]
    if shift:
        row = score(
            f, frames, tr, depth=3, panel=panel, floor_offset=1, starts_open=True
        )
        checks = [
            ((7, 6), (2, 6, 12), (3, 20, 25, 30, 47)),
            ((6, 7), (6, 16), (7, 24, 29, 34, 51)),
            ((1, 5), (16,), (19, 34, 63)),
            ((7, 1), (25,), (18, 37, 53)),
        ]
    else:
        row = riser8.grade(f, frames, tr, score, depth=3, panel=panel)
        checks = [((7, 6), (2, 6, 12), (3, 25, 47)), ((6, 7), (2, 6, 12), (14, 25, 49))]
    writes = [e for e in tr["entries"] if e["kind"] == "set"]
    wall = walls(shift)
    require(
        all(e["pos"][2] == 3 for e in writes)
        and all(g.get(q) == panel for _, _, g in frames for q in wall),
        "hallway",
    )
    starts = [0] + [t for t, _, _ in frames[:-1]]
    for key, ((x, y), close, op) in zip(
        ("side", "corner", "left", "floor") if shift else ("side", "corner"),
        checks,
        strict=True,
    ):
        expected = [
            (t + x0 + d, on)
            for t, phase in zip(starts, [close, op] * 3, strict=True)
            for x0 in phase
            for d, on in ((0, True), (2, False))
        ]
        actual = [
            (e["tick"], "powered=true" in e["state"])
            for e in writes
            if e["pos"] == [x - shift, y, 3]
        ]
        require(actual == expected, "observer phase " + key)
        row[key] = [t for t, on in actual if on]
    if not shift:
        for t in starts[::2]:
            pulses = [
                e["pos"][:2]
                for e in writes
                if e["tick"] == t + 2
                and e["state"] == p.observer("up").replace("false", "true")
                and e["pos"][:2] in ([7, 6], [6, 7])
            ]
            require(pulses == [[7, 6], [6, 7]], "first pulse order")
    return row | dict(wall_cells=len(wall))
