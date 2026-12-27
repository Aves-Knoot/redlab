"""Move a second piston under the center and return it to the left pocket."""

from collections import deque
from functools import lru_cache
from itertools import product
from rig import advance, encode, PANEL, RING, require, c, ORIGINS
import perimeter as p

BOUNDS = (
    {(x, 1) for x in range(6)}
    | {(x, y) for x in range(4) for y in (2, 3)}
    | {(1, 0), (3, 0)}
)
BASES = ((0, 2), (1, 0), (3, 0), (0, 1), (3, 1), (5, 1))
TOP = (3, 7, 2)


def start():
    s = {q: "#" for q in (PANEL & BOUNDS) | {(1, 1)}}
    s[0, 3] = s[0, 2] = s[0, 1] = "e"
    s[1, 0] = s[2, 1] = "u"
    s[3, 0] = "U"
    s[3, 1] = "*"
    s[5, 1] = "w"
    return s


def step(g, move):
    x, y, op = move
    out = advance(g, move, BOUNDS)
    if out is None or (x, y) != (0, 2):
        return out
    # One lever drives the two left pistons. With no adjacent load the
    # short pulse above still reaches out and pulls a distant stone.
    if op == "!" and (1, 3) not in out:
        out = advance(out, (0, 3, "+"), BOUNDS)
        return None if out is None else advance(out, (0, 3, "-"), BOUNDS)
    return advance(out, (0, 3, op), BOUNDS)


def clear(g):
    return PANEL.isdisjoint(g) and all(g.get(q) == "#" for q in RING & BOUNDS)


@lru_cache(None)
def search(pulses=True):
    initial = start()
    queue = deque([(initial, None, ())])
    seen = {(frozenset(initial.items()), False)}
    while queue:
        g, opened, path = queue.popleft()
        if opened and g == initial:
            return len(seen), opened, path
        for move in product_moves(pulses):
            out = step(g, move)
            if out is None:
                continue
            mark = opened or (len(path) + 1 if clear(out) else None)
            key = frozenset(out.items()), bool(mark)
            if key not in seen:
                seen.add(key)
                queue.append((out, mark, path + (move,)))
    return len(seen), None, ()


def product_moves(pulses):
    for x, y in BASES:
        for op in "+-!" if pulses else "+-":
            yield x, y, op


def case(lever, site, delay):
    _, opened, path = search()
    require(opened, "no mechanical cycle")
    g = start()

    def layer(closed):
        result = {
            (x, y, 2): b
            for (x, y), b in p.grid(closed).items()
            if (y >= 2 and x >= 4) or (y >= 4 and x >= 1)
        }
        result.update({(x, y, 2): b for x, y, b in encode(g)})
        result[TOP] = lever("floor", "east", closed)
        return result

    switches = {}
    for x, y in BASES:
        port = (x, 3 if (x, y) == (0, 2) else y, 1)
        switches[x, y] = port
    pads = {}
    for base, (x, y, z) in switches.items():
        pads[x, y, 0] = p.STONE
        pads[x, y, z] = lever("wall", "south", base == (3, 0))
    initial = pads | layer(True)
    name = f"pocket_{site}_{delay}"
    events, frames = [], []
    t = 1
    for _ in range(3):
        for i, move in enumerate((None, *path, None)):
            closed = i == len(path) + 1
            if move:
                x, y, op = move
                port = switches[x, y]
                g = step(g, move)
                require(g is not None, "illegal action")
                for tick in [t, t + 1] if op == "!" else [t]:
                    events.append(dict(tick=tick, pos=list(port), action="use"))
                    pads[port] = lever("wall", "south", "powered=false" in pads[port])
            else:
                events.append(dict(tick=t, pos=list(TOP), action="use"))
            target = pads | layer(closed)
            if i == opened:
                require(
                    all(q[:2] not in PANEL for q in target)
                    and all(target.get((*q, 2)) == p.STONE for q in RING),
                    "frame",
                )
            if closed:
                require(target == initial, "reset")
            t += delay
            frames.append((t - 1, i == opened, target))
    return dict(
        format=1,
        id=name + "@r0",
        name=name,
        transform="r0",
        levels=c.STAGES,
        size=[7, 8, 3],
        origin=ORIGINS[site],
        margin=3,
        settle=1,
        ticks=t - 1,
        blocks=sorted([*q, b] for q, b in initial.items()),
        stimuli=events,
    ), frames


def cases(lever):
    for site, delay in product(range(2), (11, 16)):
        yield case(lever, site, delay)


def grade(f, frames, tr, *, plane=2, raise_by=0):
    panel = {(x, y + raise_by) for x, y in PANEL}
    ring = {(x, y + raise_by) for x, y in RING}
    require(
        "unsupported" not in tr
        and tr["fixture"] == f["id"]
        and tr["origin"] == f["origin"]
        and tr["ticks"] == f["ticks"],
        "trace identity",
    )
    require(sorted(tr["initial"]) == f["blocks"], "setup")
    g = {tuple(e[:3]): e[3] for e in tr["initial"]}
    initial = g.copy()
    require(all(g.get((*q, plane)) == p.STONE for q in panel), "initial closure")
    writes = [e for e in tr["entries"] if e["kind"] == "set"]
    require(
        [
            (e["tick"], e["pos"])
            for e in writes
            if e["state"].startswith("minecraft:lever[")
        ]
        == [(s["tick"], s["pos"]) for s in f["stimuli"]],
        "lever drift",
    )
    it = iter(writes)
    e = next(it, None)
    last = 0
    opens = []
    resets = []
    for t, opened, target in frames:
        while e and e["tick"] <= t:
            require(last <= e["tick"], "write order")
            last = e["tick"]
            pos = tuple(e["pos"])
            require(
                all(0 <= a < b for a, b in zip(pos, f["size"], strict=True)),
                "write outside box",
            )
            if e["state"] == "minecraft:air":
                g.pop(pos, None)
            else:
                g[pos] = e["state"]
            e = next(it, None)
        diff = sorted(
            pos for pos in g.keys() | target.keys() if g.get(pos) != target.get(pos)
        )
        require(not diff, f"{f['name']} stage at {t} differs at {diff}")
        if opened:
            require(
                all(q[:2] not in panel for q in g)
                and all(g.get((*q, plane)) == p.STONE for q in ring),
                "blocked",
            )
            opens.append(t)
        if t % (f["ticks"] // 3) == 0:
            require(initial == g, "reset")
            resets.append(t)
    require(e is None and len(opens) == len(resets) == 3 and g == initial, "incomplete")
    return dict(
        events=len(tr["entries"]),
        writes=len(writes),
        stages=len(frames),
        uses=len(f["stimuli"]),
        opens=opens,
        resets=resets,
    )
