"""Let the middle side piston trigger the three floor pistons in a 6 by 9 plane."""

from itertools import product
from rig import ORIGINS, RING, c, require
from triplet import GLASS, dust
import perimeter as p
import coupled as q

HOLE = set(product(range(1, 4), range(3, 6)))
FRAME = {(x - 1, y + 1) for x, y in RING}
F = (0, 7, 0)
H = (5, 6, 0)
HEAD = "minecraft:piston_head[facing=west,short=false,type=sticky]"
EXTRA = (16, 20)


def grid(lever, closed, src, panel=p.STONE):
    # One click works for the single-stroke ceiling. The double still needs a script.
    double = src == "pair"
    g = {(0, y, 0): panel for y in (3, 4, 5)}
    for x in (1, 2, 3):
        g[x, 1, 0] = p.piston("up")
        g[x, 3 if closed else 2, 0] = panel
    g[4, 3, 0] = g[2, 4, 0] = panel
    if closed or not double:
        g[1, 4, 0] = panel
    for y in (4, 5):
        g[5, y, 0] = p.piston("west", closed and not double)
        g[3 if closed else 4, y, 0] = panel
        if closed and not double:
            g[4, y, 0] = HEAD
    # Watch the piston above. The two branches split at (5,1).
    for y in (3, 2, 1):
        g[5, y, 0] = p.observer("up")
    for x, y in ((4, 1), (4, 0), (3, 0), (1, 0)):
        g[x, y, 0] = p.observer("east")
    g[5, 0, 0] = g[2, 0, 0] = p.DROPPER
    g[0, 0, 0] = p.STONE
    g[0, 1, 0] = dust("east", "west", "north", "south")
    if double:
        top = q.grid(q.h.CLOSED if closed else q.h.OPEN, lever)
        g.update({k: b if b != p.STONE else panel for k, b in top.items() if k[1] >= 6})
        if closed:
            g[1, 5, 0] = g[2, 5, 0] = panel
        return g
    for x in (1, 2):
        g[x, 7, 0] = p.piston("down")
        g[x, 5 if closed else 6, 0] = panel
    g[3, 6, 0] = panel
    g[3, 7, 0] = g[4, 7, 0] = GLASS
    for x in range(1, 5):
        g[x, 8, 0] = dust("east", "west")
    g[5, 8, 0] = p.STONE
    g[5, 7, 0] = p.observer("down")
    if src == "inside":
        g[H] = lever("ceiling", "east", closed)
    else:
        g[H] = p.NOTE.replace("false", "true") if closed else p.NOTE
        if src == "wall":
            g[5, 6, 1] = lever("wall", "south", closed)
        else:
            require(src == "rep", "unknown feed")
            g[5, 6, 1] = p.REPEATER if closed else p.REPEATER.replace("true", "false")
            g[5, 5, 1] = g[5, 5, 2] = GLASS
            g[5, 6, 2] = lever("floor", "east", closed)
    return g


def program(extra=EXTRA):
    t = 1
    uses = []
    ends = []
    for script in (q.TOP_OPEN, q.TOP_CLOSE):
        for changes, dt in q.h.steps(script, 8):
            for key, op in changes:
                pos = F if key == "F" else H
                for tick in [t, t + 1] if op == "!" else [t]:
                    uses.append((tick, pos))
            t += dt
        t += 28
        ends.append(t - 1)
    uses.extend((t, H) for t in extra)
    uses.sort(key=lambda x: x[0])
    return uses, ends


def case(lever, src, site=0, panel=p.STONE, extra=EXTRA, cycles=3):
    initial, opened = [grid(lever, b, src, panel) for b in (True, False)]
    depth = max(k[2] for k in initial) + 1
    if src == "pair":
        uses, ends = program(extra)
    else:
        delay = 32 if site == 0 else 57
        uses = [(t, (5, 6, depth - 1)) for t in (1, delay + 1)]
        ends = [delay, delay * 2]
    name = f"arc_{src}_{site}_{panel[10:]}"
    frames = []
    events = []
    for i in range(cycles):
        base = i * ends[-1]
        events.extend(
            dict(pos=list(pos), tick=t + base, action="use") for t, pos in uses
        )
        frames.extend([(base + ends[0], 15, opened), (base + ends[1], 24, initial)])
    return dict(
        format=1,
        id=name + "@r0",
        name=name,
        transform="r0",
        levels=c.STAGES,
        size=[6, 9, depth],
        origin=ORIGINS[site],
        margin=3,
        settle=1,
        ticks=frames[-1][0],
        blocks=sorted([*k, s] for k, s in initial.items()),
        stimuli=events,
    ), frames


def cases(lever):
    for src, site, panel in product(
        ("inside", "wall", "rep", "pair"), range(2), (p.STONE, p.QUARTZ)
    ):
        yield case(lever, src, site, panel)


def grade(f, frames, tr):
    require(
        "unsupported" not in tr
        and tr["fixture"] == f["id"]
        and tr["origin"] == f["origin"]
        and tr["ticks"] == f["ticks"],
        "trace identity",
    )
    require(sorted(tr["initial"]) == f["blocks"], "arc setup")
    g = {tuple(b[:3]): b[3] for b in tr["initial"]}
    initial = g.copy()
    panel = g[1, 4, 0]
    require(
        panel in (p.STONE, p.QUARTZ) and all(g.get((*k, 0)) == panel for k in HOLE),
        "initial panels",
    )
    src = f["name"].split("_")[1]
    pair = src == "pair"
    stuck = {(2, 4)} if pair else {(1, 4), (2, 4)}
    require(
        len(frames) == 6 and len(f["stimuli"]) == (60 if pair else 6), "schedule size"
    )
    writes = [e for e in tr["entries"] if e["kind"] == "set"]
    require(
        [
            (e["tick"], e["pos"])
            for e in writes
            if e["state"].startswith("minecraft:lever[")
        ]
        == [(e["tick"], e["pos"]) for e in f["stimuli"]],
        "arc inputs",
    )
    require(
        all(a["tick"] <= b["tick"] for a, b in zip(writes, writes[1:]))
        and all(1 <= e["tick"] <= f["ticks"] for e in writes),
        "tick order",
    )
    base = 0
    samples = []
    for i, (end, _, target) in enumerate(frames):
        events = [e for e in writes if base < e["tick"] <= end]
        opened = i % 2 == 0
        uses = [e for e in f["stimuli"] if base < e["tick"] <= end]
        require(
            len(uses) == ((14 if opened else 6) if pair else 1)
            and uses[0]["tick"] == base + 1,
            "input count",
        )
        for e in events:
            k = tuple(e["pos"])
            require(
                all(0 <= a < n for a, n in zip(k, f["size"], strict=True)), "outside"
            )
            require(k[2] != 0 or k[:2] not in stuck, "blocked cell changed")
            if e["state"] == "minecraft:air":
                g.pop(k, None)
            else:
                g[k] = e["state"]
        require(g == target and (opened or g == initial), "arc endpoint")
        clear = {k for k in HOLE if (*k, 0) not in g}
        frame = {k for k in FRAME if g.get((*k, 0)) == panel}
        require(clear == (HOLE - stuck if opened else set()), "aperture")
        if opened:
            require(frame == FRAME, "rim")
        floors = []
        for x in (1, 2, 3):
            pulse = [
                e["tick"] - base
                for e in events
                if e["pos"] == [x, 1, 0] and e["state"] == p.piston("up", True)
            ]
            expected = (
                ([18, 23, 28, 33, 38] if opened else [17])
                if pair
                else [10 if src == "rep" else 9]
            )
            require(
                pulse == [t + (2 if x == 1 else 0) for t in expected], "floor edges"
            )
            floors.append(pulse)
        samples.append(
            dict(
                clear=len(clear),
                frame=len(frame),
                last=events[-1]["tick"] - base,
                floor=floors,
                uses=len(uses),
            )
        )
        base = end
    return dict(events=len(tr["entries"]), samples=samples)
