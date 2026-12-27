"""Two subtraction gates control the full seven-wide mechanism."""

from itertools import product
import crown
import perimeter as p
from triplet import GLASS, dust, repeater
from rig import ORIGINS, RING, c, require

SW = (23, 7, 0)
DEPTH = 3
SHELL = {(x, y + 1, z) for x, y in RING for z in range(7) if z != DEPTH}
NOISE = (0, 4, 1)


DEFAULT_DELAYS = (2, 2, 4, 4)


def board(build, lever, delays):
    """Open snapshot relative to the mechanism plane. All delays in redstone ticks."""
    short, floor, first, second = delays
    t = 14
    early = 9
    g = {(x, y, 0): s for (x, y, z), s in crown.narrow(build, lever)[1].items()}
    g[0, 1, 0] = p.observer("east")
    g[2, 1, 0] = p.STONE
    g[6, 7, 0] = p.DROPPER
    g[6, 8, 0] = dust("east", "west")

    def put(x, y, z, b, support=GLASS):
        require((x, y, z) not in g, "wire overlap")
        g[x, y, z] = b
        g.setdefault((x, y - 1, z), support)

    def wire(x, y, z, s, stone=False, up=None):
        dirs = dict(n="north", s="south", e="east", w="west")
        put(
            x,
            y,
            z,
            dust(*(dirs[q] for q in s), up=dirs.get(up)),
            p.STONE if stone else GLASS,
        )

    def line(y, z, start, end, total):
        # repeater path ending at end including last repeater
        n = start - end + 1
        require(1 <= total <= n * 4, "delay out of range")
        nr = min(total, n)
        for x in range(start, end - 1, -1):
            if x - end >= nr:
                wire(x, y, z, "ew")
            else:
                d = min(4, total - (x - end))
                total -= d
                put(x, y, z, repeater("east", d))

    g[SW] = lever("wall", "east", False)
    g[22, 7, 0] = p.STONE
    for z, s in [(-3, "esw"), (-2, "ns"), (-1, "nw"), (1, "sw"), (2, "ns"), (3, "nw")]:
        wire(22, 7, z, s, z == -3)
    for y in (7, 5):
        put(7, y, 0, repeater("east"))
    last = 0 if short is None else 3
    for z in range(-3, last + 1):
        wire(
            8,
            7,
            z,
            ("n" if z > -3 else "")
            + ("s" if z < last else "")
            + ("e" if z in [-3, 0, 3] else "")
            + ("w" if z == 0 else ""),
        )
    line(7, 0, 21, 12, t - 1)
    for x in (9, 10, 11):
        wire(x, 7, 0, "ews" if x == 11 else "ew")
    for x in (9, 10):
        wire(x, 7, -3, "ew")
    # Close pulse at t-9. Release pulse at t+8 with width 11 before the split.
    for x, z, side, rear, flank in [
        (12, -3, 1, t - early - 3, t - early - 1),
        (13, 3, -1, t + 17, t + 6),
    ]:
        line(7, z, 21, x + 1, rear)
        line(7, z + side * 2, 21, x + 1, flank - 1)
        wire(x, 7, z + side * 2, "es" if side < 0 else "en")
        put(x, 7, z + side, repeater("north" if side < 0 else "south"))
        put(x, 7, z, "minecraft:comparator[facing=east,mode=subtract,powered=false]")
        put(x - 1, 7, z, repeater("east"))
    # The first comparator also supplies the middle piston on its leading edge.
    g[12, 6, -3] = p.observer("up")
    g[12, 5, -3] = p.STONE
    line(5, -3, 11, 9, 3)
    for z in range(-3, 1):
        wire(8, 5, z, "es" if z == -3 else "nw" if z == 0 else "ns")
    # Split one pulse three ways. The observer's second edge lands inside
    # the long pulse, so the combined upper line stays high throughout it.
    wire(11, 7, 3, "en", True)
    if short is None:
        # With coincident rising edges the longer path can supply both.
        g[9, 6, 3] = p.STONE
    else:
        g[10, 7, 3] = p.observer("east")
        put(9, 7, 3, repeater("east", short), p.STONE)
    put(10, 6, 3, repeater("east", floor))
    for z, delay in [(2, first), (1, second)]:
        put(11, 7, z, repeater("south", delay))
    # The stone supporting the short branch also relays the lower pulse.
    wire(9, 5, 3, "ew", True)
    for x in range(8, 4, -1):
        wire(x, x - 4, 3, "ew", True, "e")
    wire(4, 1, 3, "ewn")
    wire(3, 1, 3, "ew")
    wire(2, 1, 3, "en")
    wire(2, 1, 2, "ns")
    put(2, 1, 1, repeater("south"))
    # Bring steady power to the floor via the other staircase.
    wire(23, 6, -3, "ws", True, "w")
    for z in range(-2, 3):
        wire(23, 3 - z, z, "ns" if z < 2 else "nw", True, "n")
    line(1, 2, 22, 5, t - 1)
    wire(4, 1, 2, "es")

    return g


def strength(x, y, z):
    """Closed wire levels from distance to the nearest steady source."""
    if x == 23:
        return 9 - z
    if y == 7:
        if (x, z) in ((12, -1), (13, 1)):
            return 15
        if x >= 12:
            return 16 - abs(z) - (22 - x)
        if z == 0:
            return 15 - (11 - x)
        if x == 8:
            return 12 - abs(z)
        if z == -3:
            return 9 - (x - 8)
        return 0
    if z == 2 and y == 1 and x > 4:
        return 6 - (22 - x)
    if (x, y, z) == (2, 1, 2):
        return 11  # Corner is fed via z=3.
    if z == 3 or (y == 1 and z == 2):
        return 15 - abs(x - 4) - abs(z - 2)
    return 0


def grids(build, lever, panel, delays=DEFAULT_DELAYS):
    off = board(build, lever, delays)
    on = {q: s for q, s in off.items() if q[2] != 0 or q[0] > 6}
    on.update(crown.narrow(build, lever)[0])
    on[0, 1, 0] = p.observer("east")
    on[2, 1, 0] = p.STONE
    on[6, 7, 0] = p.DROPPER.replace("false", "true")
    on[6, 8, 0] = dust("east", "west", power=15)
    on[SW] = lever("wall", "east", True)
    low = {
        (7, 5, 0),
        (11, 7, -3),
        (12, 7, 3),
        (9, 7, 3),
        (10, 6, 3),
        (11, 7, 1),
        (11, 7, 2),
    }
    low.update((x, 5, -3) for x in (9, 10, 11))
    for q, s in list(on.items()):
        x, y, z = q
        if x <= 6 and z == 0:
            continue
        if s.startswith("minecraft:redstone_wire"):
            on[q] = s.replace("power=0", f"power={strength(x, y, z)}")
        if s.startswith("minecraft:repeater") and q not in low:
            on[q] = s.replace("powered=false", "powered=true")

    def surround(g):
        out = {
            (x, y, z + DEPTH): panel if s == p.STONE else s
            for (x, y, z), s in g.items()
        }
        require(not SHELL.intersection(out), "hallway overlap")
        return out | {q: panel for q in SHELL}

    return surround(off), surround(on)


def cases(build, lever):
    for site, panel in product(range(2), (p.STONE, p.QUARTZ)):
        opened, closed = grids(build, lever, panel)
        for kind in ("direct", "noise", "rep"):
            feed = kind == "rep"
            noise = kind == "noise"
            switch = [24 if feed else 23, 7, DEPTH]
            extra = 24 * (site ^ int(panel == p.QUARTZ) ^ noise)
            name = f"shared_{panel[10:]}_{site}_{kind}"
            events = []
            frames = []
            t = 0
            for _ in range(3):
                for length, k, target in [(96, 20, closed), (120, 15, opened)]:
                    events.append(dict(tick=t + 1, pos=switch, action="use"))
                    g = target.copy()
                    if feed:
                        # Replace the lever with the repeater at the same attachment face.
                        g[23, 7, DEPTH] = repeater("east", 1, k == 20)
                        g[23, 6, DEPTH] = g[24, 6, DEPTH] = GLASS
                        g[24, 7, DEPTH] = lever("floor", "east", k == 20)
                    if noise:
                        events.append(
                            dict(tick=t + length - 8, pos=list(NOISE), action="use")
                        )
                        g[NOISE] = lever("floor", "east", k == 20)
                        g[0, 3, 1] = GLASS
                    t += length + extra
                    frames.append((t, k, g))
            yield (
                dict(
                    format=1,
                    id=name + "@r0",
                    name=name,
                    transform="r0",
                    levels=c.STAGES,
                    size=[25 if feed else 24, 9, 7],
                    origin=ORIGINS[site],
                    margin=3,
                    settle=1,
                    ticks=t,
                    blocks=sorted([*q, b] for q, b in frames[-1][2].items()),
                    stimuli=events,
                ),
                frames,
            )
