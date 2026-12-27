"""Fixed parking pistons, a torch and nine test levers inside 6×9×1."""

from itertools import product
from split import encode
from rig import ORIGINS, c, require

CLOSED = (
    ".d....",
    ".dd...",
    "e...w.",
    "####.w",
    "####.w",
    "####.w",
    "...*W.",
    ".uu...",
    "..u...",
)
OPEN = (
    ".d....",
    ".dd...",
    "e###w.",
    "#...#w",
    "#...#w",
    "#...#w",
    ".###w.",
    ".uu...",
    "..u...",
)
PADS = [(0, 0), (0, 8), (3, 8), (4, 8), (5, 1), (5, 7)]
CONTROLS = {
    "F": (0, 7, "ceiling", "east"),
    "R": (2, 8, "wall", "west"),
    "T": (4, 7, "ceiling", "east"),
    "U": (3, 7, "ceiling", "east"),
    "H": (5, 6, "ceiling", "east"),
    "L": (5, 2, "floor", "east"),
    "A": (0, 1, "floor", "east"),
    "Z": (1, 0, "wall", "east"),
    "K": (4, 0, "ceiling", "east"),
}
OPENING = "L! F+ F-1 F+T+ T-F- R+F+ F-R- R! F! U+ H+ H- U- Z+ Z-K- K+ K- K+Z+ K-Z- K+"
CLOSING = "A! K-3 K+ Z! Z! L! U+1 H+1 U-H- F! R+ F+ R- R! T! F- F!"

REDUCED_OPEN = "L! F+ F-1 F+H+ H-F- R+F+ F-R- R! R+ R- F! Z+ Z-K- K+ K- K+Z+ K-Z- K+"
REDUCED_CLOSE = "K-1 Z+2 K+Z- Z! Z! L! F! R+ F+ R- R! H! F- F!"


def grid(rows, lever, reduced=False):
    g = {(x, y, 0): "minecraft:glass" for x, y in PADS}
    g[0, 2, 0] = "minecraft:obsidian"
    g[4, 1, 0] = "minecraft:stone"
    g[3, 1, 0] = "minecraft:redstone_wall_torch[facing=west,lit=false]"
    for k, (x, y, face, d) in CONTROLS.items():
        if reduced and k in "AUT":
            continue
        g[x, y, 0] = lever(face, d, k == "K")
    if reduced:
        del g[4, 8, 0]
    stones = {
        (x, 8 - i): s
        for i, row in enumerate(rows)
        for x, s in enumerate(row)
        if s != "."
    }
    for x, y, state in encode(stones):
        require((x, y, 0) not in g, "overlap")
        g[x, y, 0] = state
    return g


def steps(command, h):
    for group in command.split():
        duration = h
        if group[-1].isdigit():
            duration = int(group[-1])
            group = group[:-1]
        yield list(zip(group[::2], group[1::2], strict=True)), duration


def build(lever, site, h, reduced=False, trim=False):
    name = f"handoff_{site}_{h}"
    if reduced:
        name = name.replace("handoff", "six")
    opening, closing = (REDUCED_OPEN, REDUCED_CLOSE) if reduced else (OPENING, CLOSING)
    if trim:
        require(reduced, "trim requires six levers")
        name = name.replace("six", "trim")
        opening = opening.replace(" R! R+", " R+")
        closing = closing.replace(" L! F!", " L!")
    initial = grid(CLOSED, lever, reduced)
    opened = grid(OPEN, lever, reduced)
    events = []
    frames = []
    t = 1
    active = {"K"}
    for _ in range(3):
        for commands, stage, expected in [
            (opening, 15, opened),
            (closing, 24, initial),
        ]:
            for changes, duration in steps(commands, h):
                for key, op in changes:
                    require((key in active) == (op == "-"), "polarity")
                    if op == "+":
                        active.add(key)
                    elif op == "-":
                        active.remove(key)
                    else:
                        require(op == "!" and duration > 1, "pulse")
                    x, y = CONTROLS[key][:2]
                    for dt in range(2 if op == "!" else 1):
                        events.append(dict(tick=t + dt, pos=[x, y, 0], action="use"))
                t += duration
            require(active == {"K"}, "switch drift")
            frames.append((t - 1, stage, expected.copy()))
    events.sort(key=lambda e: e["tick"])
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
        ticks=t - 1,
        blocks=sorted([*p, b] for p, b in initial.items()),
        stimuli=events,
    ), frames


def cases(lever, reduced=False, trim=False):
    for site, h in product(range(2), (8, 10, 12)):
        yield build(lever, site, h, reduced, trim)
