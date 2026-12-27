"""One lever drives the complete 3×3 mechanism via four timed comparator outputs."""

from itertools import product
import branch
import triplet
from triplet import repeater, dust, GLASS, TRIGGER
from perimeter import STONE
from rig import require

# Relative propagation times in redstone ticks, measured at the two final repeaters.
LOW = (39, 63, 68, 71)
HIGH = (41, 52, 87, 89)
GATE = 26
SIZE = [24, 10, GATE + 3]


def controller(g, closed, low=LOW, high=HIGH):
    g = g.copy()
    active = not closed

    def put(x, y, z, b, support=GLASS):
        require((x, y, z) not in g, "overlapping wires")
        g[x, y, z] = b
        g.setdefault((x, y - 1, z), support)

    def delay(x, y, z, face, n=1, feed=False):
        put(x, y, z, repeater(face, n, active and feed))

    def wire(x, y, z, sides, level=0, support=GLASS, up=None):
        names = dict(n="north", e="east", s="south", w="west")
        put(
            x,
            y,
            z,
            dust(*(names[k] for k in sides), power=level * active, up=up),
            support,
        )

    # Replace both auxiliary levers with isolated feeds.
    g[branch.AUX] = repeater("west")
    wire(2, 2, 3, "es")
    g[triplet.TAIL] = dust("north", "south")
    g[8, 5, 3] = GLASS
    g[8, 7, 3] = STONE
    delay(9, 7, 3, "east")
    g[10, 7, 3] = STONE
    delay(11, 7, 3, "east")
    wire(12, 7, 3, "sw")
    # The trigger's support feeds the two timers. A staircase brings
    # the lower path down to floor level.
    delay(12, 6, 0, "west", feed=True)
    g[13, 6, 0] = STONE
    wire(13, 7, 0, "ns", 15)
    delay(14, 6, 0, "west", feed=True)
    wire(15, 6, 0, "sw", 15, STONE)
    for z in range(1, 5):
        wire(15, 6 - z, z, "ns", 15 - z, STONE, "north")
    delay(15, 2, 5, "north", feed=True)
    for z in range(1, 6):
        delay(13, 7, z, "north", feed=True)
    for y, x0, xout, start, edges in [(2, 15, 2, 3, low), (7, 13, 12, 6, high)]:
        for x in range(x0, 24):
            sides = (
                "en"
                if x == x0
                else "sw"
                if x == 23
                else "esw"
                if x in (16, 18, 21)
                else "ew"
            )
            wire(x, y, 6, sides, 15 + x0 - x)
        # Combine two isolated pulse outputs, then carry them back.
        turns = [6, 12, 18, 24] if y == 7 else [8, 14, 20, 26]
        across = [7, 14] if y == 2 else [15]
        for x in range(xout, 22):
            if x in across:
                delay(x, y, GATE + 2, "east")
            else:
                wire(
                    x,
                    y,
                    GATE + 2,
                    "en"
                    if x == xout
                    else "enw"
                    if x == 16
                    else "nw"
                    if x == 21
                    else "ew",
                )
        for z in range(4, GATE + 2):
            if z in turns:
                delay(xout, y, z, "south")
            else:
                wire(xout, y, z, "ns")
        final = len(turns) + len(across) + 1 + (2 if y == 2 else 3)
        for j, (x, edge) in enumerate(zip((16, 18, 21, 23), edges, strict=True)):
            # One tick for the comparator, one more on its side input.
            left = edge - start - final - 1 - j % 2
            count = GATE - 7
            require(count <= left <= count * 4, "unreachable delay")
            for z in range(7, GATE):
                n = min(4, left - (GATE - z - 1))
                delay(x, y, z, "north", n, True)
                left -= n
            if j % 2:
                wire(x, y, GATE, "nw", 15)
                delay(x - 1, y, GATE, "east", feed=True)
            else:
                delay(x, y, GATE + 1, "north")
                put(
                    x,
                    y,
                    GATE,
                    "minecraft:comparator[facing=north,mode=subtract,powered=false]",
                )
    return g


def case(build, lever, site, extra, cycles=3, low=LOW, high=HIGH):
    _, frames = branch.case(build, lever, 175, site, 0, cycles=1)
    initial = controller(frames[1][2], True, low, high)
    goal = controller(frames[0][2], False, low, high)
    return triplet.fixture(
        f"sequencer_{site}_{extra}",
        SIZE,
        initial,
        goal,
        {TRIGGER: [1]},
        {TRIGGER: [1]},
        site,
        extra,
        cycles,
        close_wait=224,
    )


def cases(build, lever):
    for site, extra in product(range(2), (0, 32)):
        yield case(build, lever, site, extra)


def grade(f, frames, trace, score):
    row = score(f, frames, trace, floor_offset=2, x_offset=2)
    starts = [0] + [t for t, _, _ in frames[:-1]]
    require(
        f["size"] == SIZE
        and row["uses"] == 6
        and f["stimuli"]
        == [dict(tick=t + 1, pos=list(TRIGGER), action="use") for t in starts],
        "single trigger",
    )
    require(
        [tuple(b[:3]) for b in f["blocks"] if b[3].startswith("minecraft:lever[")]
        == [TRIGGER],
        "extra lever",
    )
    signals = {
        (16, 2, GATE): ([60, 108], []),
        (21, 2, GATE): ([118, 124], []),
        (16, 7, GATE): ([64, 86], []),
        (21, 7, GATE): ([156, 160], []),
        (4, 2, 1): ([10, 78, 126, 136, 142], [6]),
        (3, 9, 0): ([40, 108, 156, 166, 172], [36]),
        triplet.FRONT: ([2, 4], [2, 4]),
        triplet.REAR: ([6, 8, 12, 14, 82, 104, 174, 178], [6, 8, 12, 14]),
    }
    writes = {pos: [] for pos in signals}
    last = []
    index = 0
    for e in trace["entries"]:
        if e["kind"] != "set":
            continue
        t = e["tick"]
        pos = tuple(e["pos"])
        if pos in signals:
            writes[pos].append((t, "powered=true" in e["state"]))
        while t > frames[index][0]:
            index += 1
        if len(last) == index:
            last.append(0)
        last[index] = t - starts[index]
    for pos, pair in signals.items():
        times = [t + delay for i, t in enumerate(starts) for delay in pair[i % 2]]
        expected = [
            (t, (i % 2 == 0) != (pos in ((4, 2, 1), (3, 9, 0))))
            for i, t in enumerate(times)
        ]
        require(writes[pos] == expected, f"timing at {pos}")
    return row | dict(last_write=last)


def surround(grid):
    """Turn the third pulse behind the doorway and fill the passage walls."""
    g = grid.copy()
    for z in range(2, 5):
        for y in (5, 6):
            del g[7, y, z]
    g[8, 6, 2] = dust("north", "south", "east")
    del g[9, 6, 4], g[9, 5, 4]
    g[10, 6, 4] = repeater("north")
    g[8, 6, 4] = repeater("south")
    g[10, 6, 5] = dust("west", "north")
    g[9, 6, 5] = repeater("east")
    g[8, 6, 5] = dust("north", "east")
    for x in range(8, 11):
        g[x, 5, 5] = GLASS
    for q in walls():
        require(q not in g, "occupied hallway")
        g[q] = STONE
    return g


def walls():
    from rig import RING

    return {(x + 2, y + 2, z) for x, y in RING for z in range(1, SIZE[2])}


def passage(build, lever, site, extra, cycles=3):
    f, frames = case(build, lever, site, extra, cycles=cycles)
    closed = surround(frames[1][2])
    opened = surround(frames[0][2])
    name = f"passage_{site}_{extra}"
    f.update(
        name=name, id=name + "@r0", blocks=sorted([*q, b] for q, b in closed.items())
    )
    return f, [(t, i, opened if i == 15 else closed) for t, i, _ in frames]


def passages(build, lever):
    for site, extra in ((0, 0), (1, 32)):
        yield passage(build, lever, site, extra)


def grade_passage(f, frames, trace, score):
    row = grade(f, frames, trace, score)
    wall = walls()
    require(
        all(g.get(q) == STONE for _, _, g in frames for q in wall), "incomplete passage"
    )
    require(
        not any(
            e["kind"] == "set" and tuple(e["pos"]) in wall for e in trace["entries"]
        ),
        "wall changed",
    )
    return row | dict(wall_cells=len(wall))


def disturbance(build, lever):
    """An unrelated lever has no electrical connection to the door."""
    f, frames = passage(build, lever, 0, 0, cycles=1)
    for x, y, z in ((1, 4, 2), (9, 3, 3), (8, 3, 4)):
        pos = (x, y, z)
        start = frames[1][2].copy()
        require(pos not in start and (x, y - 1, z) not in start, "probe collision")
        start[x, y - 1, z] = GLASS
        start[pos] = lever("floor", "east", False)
        expected = start | {pos: lever("floor", "east", True)}
        name = f"passage_noise_{x}_{y}_{z}"
        yield (
            f
            | dict(
                name=name,
                id=name + "@r0",
                ticks=240,
                stimuli=[dict(tick=1, pos=list(pos), action="use")],
                blocks=sorted([*q, b] for q, b in start.items()),
            ),
            [(240, 20, expected)],
        )


def grade_noise(f, frames, trace):
    require(
        sorted(trace["initial"]) == f["blocks"]
        and trace["fixture"] == f["id"]
        and trace["ticks"] == 240
        and trace["origin"] == f["origin"],
        "probe setup",
    )
    grid = {tuple(b[:3]): b[3] for b in f["blocks"]}
    uses = []
    sensor = []
    for e in trace["entries"]:
        if e["kind"] != "set":
            continue
        pos = tuple(e["pos"])
        require(all(0 <= a < b for a, b in zip(pos, SIZE, strict=True)), "outside box")
        if e["state"].startswith("minecraft:lever["):
            uses.append((e["tick"], e["pos"]))
        if pos == (2, 3, 0) and "phase=active" in e["state"]:
            sensor.append(e["tick"])
        if e["state"] == "minecraft:air":
            grid.pop(pos, None)
        else:
            grid[pos] = e["state"]
    require(sensor and uses == [(1, f["stimuli"][0]["pos"])], "stray lever")
    target = frames[0][2]
    diff = sorted(
        q for q in grid.keys() | target.keys() if grid.get(q) != target.get(q)
    )
    require(
        diff == [(3, 4, 0), (4, 4, 0)]
        and grid[(3, 4, 0)] == STONE
        and (4, 4, 0) not in grid,
        "changed disturbance outcome",
    )
    return dict(
        events=len(trace["entries"]),
        stable_closed=False,
        sensor=sensor,
        displaced=[list(q) for q in diff],
    )
