"""One lever and two subtraction comparators sharing a three-layer controller."""

from itertools import product
import crown
import perimeter as p
from shared import SHELL, NOISE
from triplet import dust, repeater, GLASS
from rig import require, ORIGINS, c


def core(build, lever, closed):
    g = crown.narrow(build, lever)[int(not closed)]
    g[0, 1, 0] = p.observer("east")
    g[2, 1, 0] = dust("north", "south", "east", "west", power=15 * closed)
    g[6, 7, 0] = p.DROPPER.replace("false", str(closed).lower())
    g[6, 8, 0] = dust("east", "west", power=15 * closed)
    return g


def board(build, lever, *, floor=3, upper=4, delay=12, mid=3):
    g = core(build, lever, False)
    t = 11

    def put(x, y, z, b, support=GLASS):
        require((x, y, z) not in g, f"overlap {(x, y, z)}")
        g[x, y, z] = b
        if support:
            g.setdefault((x, y - 1, z), support)

    def wire(x, y, z, ds, support=GLASS, up=None):
        dirs = dict(n="north", s="south", e="east", w="west")
        put(x, y, z, dust(*(dirs[q] for q in ds), up=dirs.get(up)), support)

    def line(y, z, start, end, total):
        n = start - end + 1
        require(n <= total <= n * 4, "delay")
        for x in range(start, end - 1, -1):
            dt = min(4, total - (x - end))
            put(x, y, z, repeater("east", dt))
            total -= dt

    g[21, 7, 0] = lever("wall", "east", False)
    g[20, 7, 0] = p.STONE
    wire(20, 7, -1, "ew", p.STONE)
    wire(20, 7, 1, "ew")
    put(7, 7, 0, repeater("east"))
    put(7, 5, 0, repeater("east"))
    # Tap the steady line twice. Each tap drives one comparator side at strength 15.
    for z, x, r, a in [(-1, 18, 1, 3), (1, 15, 16, 2)]:
        line(7, z, 19, x + 1, r)
        line(7, 0, (19 if z < 0 else 17), x + 1, a)
        wire(x, 7, 0, "enw" if z < 0 else "esw")
        put(x, 7, z, "minecraft:comparator[facing=east,mode=subtract,powered=false]")
    wire(17, 7, -1, "ew")
    for x in range(16, 7, -1):
        if x == 15:
            put(15, 7, -1, repeater("east"))
            continue
        wire(x, 7, -1, ("e" if x == 8 else "ew") + ("s" if x <= 9 else ""))
    line(7, 0, 14, 10, t - 1 - 5)
    for x in (9, 8):
        wire(x, 7, 0, "ewn" + ("s" if x == 9 else ""))
    # The observer under the closing comparator triggers the middle bank.
    g[18, 6, -1] = p.observer("up")
    g[18, 5, -1] = p.STONE
    for x in range(17, 10, -1):
        if x == 12:
            put(x, 5, -1, repeater("east"))
        else:
            wire(x, 5, -1, "ew")
    wire(10, 5, -1, "es")
    wire(10, 5, 0, "nw")
    line(5, 0, 9, 8, mid - 1)
    # One opening pulse fans out to the ceiling and the floor.
    line(7, 1, 14, 12, delay)
    g[11, 7, 1] = p.STONE
    wire(11, 6, 1, "nesw", p.STONE)
    put(10, 5, 1, repeater("east", floor))
    put(10, 7, 1, repeater("east", upper))
    wire(9, 7, 1, "en")
    wire(9, 5, 1, "ew", p.STONE)
    for x in range(8, 4, -1):
        wire(x, x - 4, 1, "ew", p.STONE, "e")
    wire(4, 1, 1, "ew")
    put(3, 1, 1, repeater("east"))
    g[2, 1, 1] = p.STONE
    # The steady floor drive approaches the cross from the opposite side.
    wire(21, 6, -1, "ws", p.STONE, "w")
    wire(21, 5, 0, "nw", p.STONE, "n")
    for x in (20, 19, 18):
        wire(x, x - 16, 0, "ew", p.STONE, "e")
    wire(17, 1, 0, "en", p.STONE, "e")
    wire(17, 1, -1, "sw")
    for x in range(16, 11, -1):
        wire(x, 1, -1, "ew")
    line(1, -1, 11, 4, t - 1)
    put(3, 1, -1, repeater("east"))
    g[2, 1, -1] = p.STONE
    return g


def charged(x, y, z):
    if y == 7:
        if (x in (18, 15) and z == 0) or x == 20:
            return 15
        if z == -1 and x <= 14:
            return 14 - abs(x - 9)
        if x <= 9:
            return 15 - abs(z) - (9 - x)
    if x == 21 and y == 6:
        return 14
    if z == 0 and 17 <= x <= 21 and y <= 5:
        return x - 8
    if z == -1 and y == 1:
        return x - 9
    return 0


def grids(build, lever, panel, **kw):
    opened = board(build, lever, **kw)
    closed = core(build, lever, True)
    for k, b in opened.items():
        x, y, z = k
        if x <= 6 and z == 0:
            continue
        if b.startswith("minecraft:redstone_wire"):
            b = b.replace("power=0", f"power={charged(x, y, z)}")
        elif b.startswith("minecraft:repeater") and (
            (y == 7 and (z == 0 or x >= 16)) or (y == 1 and z == -1)
        ):
            b = b.replace("powered=false", "powered=true")
        elif "lever[" in b:
            b = b.replace("false", "true")
        closed[k] = b

    def surround(g):
        cells = {
            (x, y, z + 3): panel if state == p.STONE else state
            for (x, y, z), state in g.items()
        }
        require(SHELL.isdisjoint(cells), "hallway overlap")
        return cells | dict.fromkeys(SHELL, panel)

    return surround(opened), surround(closed)


def cases(build, lever):
    for site, panel in product(range(2), (p.STONE, p.QUARTZ)):
        opened, closed = grids(build, lever, panel)
        for kind in ("direct", "noise", "rep"):
            feed = kind == "rep"
            noise = kind == "noise"
            switch = [22 if feed else 21, 7, 3]
            extra = 24 * (site ^ int(panel == p.QUARTZ) ^ noise)
            name = f"thin_{panel[10:]}_{site}_{kind}"
            events = []
            frames = []
            t = 0
            for _ in range(3):
                for length, k, target in [(96, 20, closed), (120, 15, opened)]:
                    events.append(dict(tick=t + 1, pos=switch, action="use"))
                    g = target.copy()
                    if feed:
                        # Replace the lever with the repeater at the same attachment face.
                        g[21, 7, 3] = repeater("east", 1, k == 20)
                        g[21, 6, 3] = g[22, 6, 3] = GLASS
                        g[22, 7, 3] = lever("floor", "east", k == 20)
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
                    size=[23 if feed else 22, 9, 7],
                    origin=ORIGINS[site],
                    margin=3,
                    settle=1,
                    ticks=t,
                    blocks=sorted([*q, b] for q, b in frames[-1][2].items()),
                    stimuli=events,
                ),
                frames,
            )


def cropped(build, lever):
    """Keep the passage walls within the three operating layers only."""
    for f, frames in cases(build, lever):
        if not f["name"].endswith("_direct"):
            continue
        name = f["name"].replace("thin_", "thin_core_")
        targets = []
        for t, stage, g in frames:
            short = {(x, y, z - 2): b for (x, y, z), b in g.items() if 2 <= z <= 4}
            require(
                all(k in SHELL for k in g if k[2] not in range(2, 5)),
                "cropped hardware",
            )
            targets.append((t, stage, short))
        yield (
            f
            | dict(
                name=name,
                id=name + "@r0",
                size=[22, 9, 3],
                stimuli=[e | dict(pos=[21, 7, 1]) for e in f["stimuli"]],
                blocks=sorted([*k, b] for k, b in targets[-1][2].items()),
            ),
            targets,
        )

        # Test immediate reuse after the last expected write in each phase.
        short_name = name.replace("_direct", "_rapid")
        end = 0
        events = []
        fast = []
        for _, stage, target in targets:
            events.append(dict(tick=end + 1, pos=[21, 7, 1], action="use"))
            end += 42 if stage == 20 else 90
            fast.append((end, stage, target))
        yield (
            f
            | dict(
                name=short_name,
                id=short_name + "@r0",
                ticks=end,
                size=[22, 9, 3],
                stimuli=events,
                blocks=sorted([*k, b] for k, b in targets[-1][2].items()),
            ),
            fast,
        )
