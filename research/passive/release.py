"""Sensor-free one-lever controller for the seven-wide door, starting open."""

from itertools import product
import crown
import perimeter as p
from triplet import GLASS, dust, repeater
from rig import ORIGINS, RING, c, require

NOISE = (0, 4, 1)


def wall(depth):
    return {(x, y + 1, z) for x, y in RING for z in range(depth + 9) if z != depth}


def board(build, lever, small=False, *, fw=2, aw=11, at=11, ft=12, fl=17, flen=10):
    """Build the circuit in the open state. Delays here are in redstone ticks.

    The short and long upper pulses start at ft and fl with widths fw and flen.
    The lower pulse begins at at and lasts aw. All offsets use the steady
    feed as time zero. Subtract three ticks per gate for comparator,
    isolation repeater and final input repeater.
    """
    t = 17
    early = 9
    ep = 3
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
        # Place dust first when the shortest possible repeater line is too slow.
        n = start - end + 1
        require(1 <= total <= n * 4, "unreachable delay")
        nr = min(total, n)
        for x in range(start, end - 1, -1):
            if x - end >= nr:
                wire(
                    x,
                    y,
                    z,
                    "ewn" if (x, y, z) == (25, 5, 1) else "ew",
                    up="n" if (x, y, z) == (25, 5, 1) else None,
                )
            else:
                d = min(4, total - (x - end))
                total -= d
                put(x, y, z, repeater("east", d))

    def gate(y, z, start, side, rear, flank, obs=False):
        # The faster path sets the leading edge. Swapping the delays selects release.
        line(y, z, start, 11, rear)
        line(y, z + side * 2, start, 11, flank - 1)
        wire(10, y, z + side * 2, "es" if side < 0 else "en")
        put(10, y, z + side, repeater("north" if side < 0 else "south"))
        put(10, y, z, "minecraft:comparator[facing=east,mode=subtract,powered=false]")
        put(9, y, z, p.observer("east") if obs else repeater("east"))

    # The upper bus combines a steady signal with three isolated pulses.
    end = 22 if small else 23
    first = -4 if small else -2
    g[end, 8, 0] = lever("floor", "east", False)
    g[end, 7, 0] = p.STONE
    for z in range(-4, 9):
        if z == 0:
            continue
        north = "e" if small and z == 1 else "n" if z != -4 else ""
        wire(end, 7, z, north + ("s" if z < 8 else "") + ("w" if z % 2 == 0 else ""))
    for y in (7, 5):
        put(7, y, 0, repeater("east"))
    for z in range(first, 7):
        wire(
            8,
            7,
            z,
            ("n" if z > first else "")
            + ("s" if z < 6 else "")
            + ("e" if z in [first, 0, 2, 6] else "")
            + ("w" if z == 0 else ""),
        )
    line(7, 0, end - 1, 9, t - 1)
    gate(7, first, end - 1, 1 if small else -1, t - early - 3, t - early - 1)
    gate(7, 2, end - 1, 1, t + ft + fw - 3, t + ft - 3)
    gate(7, 6, end - 1, 1, t + fl + flen - 3, t + fl - 3)
    if small:
        # Read the first comparator from below to replace the dedicated middle timer.
        g[10, 6, -4] = p.observer("up")
        g[10, 5, -4] = p.STONE
        put(9, 5, -4, repeater("east"))
        wire(8, 5, -4, "es")
        for z in (-3, -2):
            put(8, 5, z, repeater("north"))
        wire(8, 5, -1, "ns")
        wire(8, 5, 0, "nw")
        g[22, 6, 1] = p.STONE
        wire(23, 6, 1, "ws", True, "w")
        for z in (2, 3, 4, 5, 6):
            wire(23, 7 - z, z, "nsw" if z == 5 else "ns" if z < 6 else "nw", True, "n")
        wire(22, 1, 6, "enw")
        for z in (2, 3, 4, 5):
            wire(
                22,
                1,
                z,
                "nws" if z == 4 else "ws" if z == 2 else "nse" if z == 5 else "ns",
                up="e" if z == 5 else None,
            )
        line(1, 6, 21, 9, t - 1)
        gate(1, 4, 21, -1, t + at + aw - 3, t + at - 3)
        for z in (4, 5, 6):
            wire(8, 1, z, "es" if z == 4 else "ns" if z == 5 else "enw")
        for x in range(7, 2, -1):
            wire(x, 1, 6, "ew")
        wire(2, 1, 6, "en")
        for z in (3, 4, 5, 2):
            wire(2, 1, z, "ns")
        put(2, 1, 1, repeater("south"))
        return g
    # The original design uses an independent closing gate at Y=5.
    wire(24, 7, 0, "ew", True)
    wire(25, 6, 0, "ews", True, "w")
    wire(26, 5, 0, "nsw", True, "w")
    for z in (1, 2, 3):
        wire(26, 5, z, "nsw" if z == 1 else "ns" if z == 2 else "nw")
    gate(5, 1, 25, 1, t - early + ep - 3, t - early + ep - 1, True)
    wire(8, 5, 1, "en")
    wire(8, 5, 0, "ws")
    for z in (-1, -2, -3, -4):
        wire(26, 5 + z, z, "ns" if z != -4 else "nsw", True, "s")
    for z in (-5, -6, -7, -8):
        wire(26, 1, z, "ns" if z in (-5, -7) else "nws" if z == -6 else "ws")
    line(1, -4, 25, 9, t - 1)
    gate(1, -6, 25, -1, t + at + aw - 3, t + at - 3)
    for z in (-6, -5, -4):
        wire(8, 1, z, "es" if z == -6 else "ns" if z == -5 else "enw")
    for x in range(7, 2, -1):
        wire(x, 1, -4, "ew")
    wire(2, 1, -4, "es")
    for z in (-3, -2):
        wire(2, 1, z, "ns")
    put(2, 1, -1, repeater("north"))
    return g


def level(x, y, z):
    """Steady closed signal strength along the dust runs, relative to the door plane."""
    if x == 10:
        return 15
    if y == 7:
        if x == 8:
            return 15 - abs(z)
        if x == 24:
            return 15
        return 16 - abs(z) - (23 - x)
    if y == 6:
        return 14
    if y == 5:
        if x == 8:
            return 0
        if z == 1 and x < 26:
            return 13 - (25 - x)
        return 13 - z - (26 - x)
    if y in (2, 3, 4):
        return 8 + y
    if x >= 11:
        return 9 - (26 - x) - abs(z + 4)
    return 15 - abs(x - 8) - abs(z + 4)


def small_level(x, y, z):
    if x == 10:
        return 15
    if y == 7:
        if x == 8:
            return 15 - abs(z)
        return 16 - abs(z) - (22 - x)
    if x == 23:
        return 15 - z
    if y == 5:
        return 0
    if x == 22:
        return 9 - abs(z - 5)
    return 15 - abs(x - 8) - abs(z - 6)


def grids(build, lever, panel, small=False, **timing):
    depth = 4 if small else 8
    shell = wall(depth)
    off = board(build, lever, small, **timing)
    core = crown.narrow(build, lever)[0]
    on = {(x, y, z): s for (x, y, z), s in off.items() if z != 0 or x > 6}
    on.update(core)
    on[0, 1, 0] = p.observer("east")
    on[2, 1, 0] = p.STONE
    on[6, 7, 0] = p.DROPPER.replace("false", "true")
    on[6, 8, 0] = dust("east", "west", power=15)
    on[22 if small else 23, 8, 0] = lever("floor", "east", True)
    low = {(7, 5, 0), (9, 7, 2), (9, 7, 6)}
    if small:
        low.update({(9, 1, 4), (9, 7, -4), (8, 5, -3), (8, 5, -2), (9, 5, -4)})
    else:
        low.update({(9, 1, -6), (9, 7, -2)})
    strength = small_level if small else level
    for q, s in list(on.items()):
        x, y, z = q
        if z == 0 and x <= 6:
            continue
        if s.startswith("minecraft:redstone_wire"):
            on[q] = s.replace("power=0", f"power={strength(x, y, z)}")
        if s.startswith("minecraft:repeater") and q not in low:
            on[q] = s.replace("powered=false", "powered=true")

    def surround(g):
        out = {
            (x, y, z + depth): panel if s == p.STONE else s
            for (x, y, z), s in g.items()
        }
        require(not shell.intersection(out), "hallway overlap")
        return out | {q: panel for q in shell}

    return surround(off), surround(on)


def cases(build, lever, mode):
    if mode == "release_feed":
        for f, frames in cases(build, lever, "release24"):
            if not f["name"].endswith("_noise"):
                yield remote(f, frames, lever)
        return
    small = mode == "release24"
    depth = 4 if small else 8
    switch = [22 if small else 23, 8, depth]
    for site, panel in product(range(2), (p.STONE, p.QUARTZ)):
        opened, closed = grids(build, lever, panel, small)
        for noise in [False, True] if small else [False]:
            extra = 24 * (site ^ int(panel == p.QUARTZ) ^ noise)
            name = f"{mode}_{panel[10:]}_{site}" + ("_noise" if noise else "")
            events = []
            frames = []
            t = 0
            for _ in range(3):
                for length, k, target in [(96, 20, closed), (120, 15, opened)]:
                    events.append(dict(tick=t + 1, pos=switch, action="use"))
                    g = target.copy()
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
                    size=[24 if small else 27, 9, depth + 9],
                    origin=ORIGINS[site],
                    margin=3,
                    settle=1,
                    ticks=t,
                    blocks=sorted([*q, b] for q, b in frames[-1][2].items()),
                    stimuli=events,
                ),
                frames,
            )


def remote(f, frames, lever):
    def power(g, on):
        g = g.copy()
        g[22, 8, 4] = lever("floor", "east", False)
        g[23, 7, 4] = repeater("east", 1, on)
        g[23, 6, 4] = g[24, 6, 4] = GLASS
        g[24, 7, 4] = lever("floor", "east", on)
        return g

    frames = [(t, k, power(g, k == 20)) for t, k, g in frames]
    name = f["name"] + "_rep"
    return f | dict(
        name=name,
        id=name + "@r0",
        size=[25, 9, 13],
        blocks=sorted([*q, s] for q, s in frames[-1][2].items()),
        stimuli=[dict(e, pos=[24, 7, 4]) for e in f["stimuli"]],
    ), frames


def grade(f, frames, tr, score):
    panel = p.QUARTZ if "quartz" in f["name"] else p.STONE
    feed = f["name"].endswith("_rep")
    thin = f["name"].startswith("thin_")
    cropped = f["name"].startswith("thin_core_")
    shared_board = thin or f["name"].startswith("shared_")
    if shared_board:
        import shared

        depth = shared.DEPTH
        shell = shared.SHELL
        if cropped:
            depth = 1
            shell = {(x, y, z - 2) for x, y, z in shell if 2 <= z <= 4}
        lever_x = 21 if thin else 23
        switch = [lever_x + int(feed), 7, depth]
    else:
        small = f["size"][0] in (24, 25)
        depth = 4 if small else 8
        shell = wall(depth)
        switch = [24, 7, 4] if feed else [22 if small else 23, 8, depth]
    noise = f["name"].endswith("_noise")
    row = score(
        f, frames, tr, depth=depth, panel=panel, floor_offset=1, starts_open=True
    )
    start = [0] + [t for t, _, _ in frames[:-1]]
    expected = [dict(tick=t + 1, pos=switch, action="use") for t in start]
    if noise:
        expected.extend(
            dict(tick=t + (88 if i % 2 == 0 else 112), pos=list(NOISE), action="use")
            for i, t in enumerate(start)
        )
        expected.sort(key=lambda e: e["tick"])
    require(row["uses"] == len(expected) and f["stimuli"] == expected, "lever schedule")
    require(
        [b[:3] for b in f["blocks"] if b[3].startswith("minecraft:lever[")]
        == (
            [list(NOISE), switch]
            if noise
            else [[22, 8, 4], switch]
            if feed and not shared_board
            else [switch]
        ),
        "extra input",
    )
    if thin:
        from hall_faces import enclosed_faces

        for _, stage, target in frames:
            enclosed_faces(target, panel, f["size"][2], stage == 20)
        signals = {
            (7, 7, 3): ([8, 12, 22], [22, 46, 68]),
            (7, 5, 3): ([14, 16], []),
            (3, 1, 2): ([22], [22]),
            (3, 1, 4): ([], [44, 66]),
            (6, 1, 3): ([40, 42], [40, 42, 62, 64, 84, 86]),
            (18, 7, 2): ([4, 8], []),
            (15, 7, 4): ([], [12, 34]),
        }
        if cropped:
            signals = {(x, y, z - 2): phases for (x, y, z), phases in signals.items()}
    elif shared_board:
        signals = {
            (7, 7, 3): ([10, 14, 28], [28, 52, 56, 62, 84]),
            (7, 5, 3): ([16, 18], []),
            (2, 1, 4): ([28], [28, 50, 72]),
            (6, 1, 3): ([46, 48], [46, 48, 68, 70, 90, 92]),
            (12, 7, 6): ([], [44, 66]),
            (10, 7, 6): ([], [46, 48, 68, 70]),
        }
    else:
        signals = {
            (7, 7, depth): ([16, 20, 34], [34, 58, 62, 68, 88]),
            (7, 5, depth): ([22, 24], []),
            (2, 1, depth + (1 if small else -1)): ([34], [34, 56, 78]),
            (6, 1, depth): ([52, 54], [52, 54, 74, 76, 96, 98]),
        }
    if feed:
        signals = {
            q: tuple([t + 2 for t in times] for times in phases)
            for q, phases in signals.items()
        }
        signals[21 if thin else 23, 7, depth] = ([2], [2])
    require(all(g.get(q) == panel for _, _, g in frames for q in shell), "wall target")
    writes = {q: [] for q in signals}
    last = [0] * 6
    i = 0
    for e in tr["entries"]:
        if e["kind"] != "set":
            continue
        q = tuple(e["pos"])
        require(q not in shell, "hallway write")
        if thin and not (noise and q == NOISE):
            require(abs(q[2] - depth) <= 1, "write outside three layers")
        tick = e["tick"]
        while tick > frames[i][0]:
            i += 1
        if noise and q == NOISE:
            continue
        last[i] = tick - start[i]
        if q in signals:
            writes[q].append((tick, "powered=true" in e["state"]))
    for q, phase in signals.items():
        expected = [base + t for i, base in enumerate(start) for t in phase[i % 2]]
        require(
            writes[q] == [(t, i % 2 == 0) for i, t in enumerate(expected)],
            f"driver {q}",
        )
    if noise:
        require(
            all(t < (88 if i % 2 == 0 else 112) for i, t in enumerate(last)),
            "response during rest",
        )
        row["disturbances"] = 6
    return row | dict(
        last=last,
        wall_cells=len(shell),
        signals={str(q): [t for t, _ in events] for q, events in writes.items()},
    )
