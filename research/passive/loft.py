"""Store the extra panel overhead in a 6 x 9 mechanism with three or four switches."""

from itertools import product
import coupled
from hall_faces import enclosed_faces
import perimeter as p
from rig import RING, require
from triplet import GLASS, dust

Z = 3
F = (0, 7)
A = (2, 8)
B = (3, 8)
K = (4, 0)
SHELL = {(x - 1, y + 1, z) for x, y in RING for z in range(7) if z != Z}
# Game ticks from the start of each phase. K starts powered.
OPEN = {
    F: [1, 25, 26, 31, 38, 44, 63, 64, 107, 108],
    A: [9, 17, 37, 45, 51, 57, 91, 99],
    B: [71, 72],
    K: [114 + i for i in coupled.LOW_OPEN],
}
CLOSE = {
    F: [1, 2],
    B: [9, 17, 53, 54],
    A: [37, 45],
    K: [76 + i for i in [1, 3, 5, 6, 8, 10, 11, 12]],
}


LINKED_OPEN = {
    F: [1, 10, 12, 20, 29, 36, 62, 100],
    A: [9, 11, 28, 37, 39, 42, 73, 74, 84, 85, 86, 97],
    K: [113 + i for i in coupled.LOW_OPEN],
}
LINKED_CLOSE = {
    F: [30, 43, 48, 49],
    A: [1, 14, 44, 45],
    K: [60 + i for i in (1, 3, 5, 6, 8, 10, 11, 12)],
}


def grid(lever, closed, panel, linked=False):
    lower = coupled.grid(coupled.h.CLOSED if closed else coupled.h.OPEN, lever)
    g = {
        (x, y, Z): panel if b == p.STONE and y >= 2 else b
        for (x, y, _), b in lower.items()
        if y < 3
        or (x == 0 and 3 <= y <= 5)
        or (x in (1, 2) and y == 3)
        or (x == 2 and y == 4)
    }
    g.update(dict.fromkeys(SHELL, panel))
    g[0, 8, Z] = GLASS
    g[0, 6, Z] = p.piston("east").replace("sticky_", "")
    g[5, 6, Z] = p.piston("west").replace("sticky_", "")
    g[1, 8, Z] = p.piston("down")
    for x in range(1, 5):
        g[x, 7, Z] = p.piston("down")
    for x in range(1, 4):
        g[x, 5 if closed else 6, Z] = panel
    g[(1, 4, Z) if closed else (4, 5, Z)] = panel
    for y in (3, 4):
        g[5, y, Z] = p.piston("west")
        g[3 if closed else 4, y, Z] = panel
    for y in (2, 5, 7):
        g[5, y, Z] = p.observer("up")
    g[5, 8, Z] = p.LAMP
    g[4, 8, Z] = dust("east", "west")
    for pt in (A, B, F):
        g[*pt, Z] = lever("ceiling" if pt == F else "floor", "east", False)
    if linked:
        g[*B, Z] = dust("east", "west")
    return g


def case(lever, site, panel, wait, linked=False):
    f, _ = coupled.build(lever, site, 8, 10)
    initial, opened = [grid(lever, c, panel, linked) for c in (True, False)]
    op, cl = (LINKED_OPEN, LINKED_CLOSE) if linked else (OPEN, CLOSE)
    mode = "loft3" if linked else "loft"
    name = f"{mode}_{site}_{panel[10:]}_{wait}"
    t = 0
    events = []
    frames = []
    for _ in range(3):
        for controls, stage, target in [(op, 15, opened), (cl, 24, initial)]:
            events.extend(
                dict(tick=t + dt, pos=[*pt, Z], action="use")
                for pt, ticks in controls.items()
                for dt in ticks
            )
            t += max(controls[K]) + wait
            frames.append((t, stage, target))
    f.update(
        name=name,
        id=name + "@r0",
        ticks=t,
        size=[6, 9, 7],
        blocks=sorted([*k, b] for k, b in initial.items()),
        stimuli=sorted(events, key=lambda e: e["tick"]),
    )
    return f, frames


def cases(lever, linked=False):
    for params in product(range(2), (p.STONE, p.QUARTZ), (18, 39)):
        yield case(lever, *params, linked=linked)


def grade(f, frames, tr, score):
    panel = p.QUARTZ if "quartz" in f["name"] else p.STONE
    row = score(f, frames, tr, depth=Z, panel=panel)
    require(row["uses"] == 138 and not row["late"], "loft schedule")
    require(
        {tuple(b[:3]) for b in f["blocks"] if b[2] != Z and b[3] == panel} == SHELL,
        "hallway",
    )
    for _, stage, target in frames:
        enclosed_faces(target, panel, f["size"][2], stage == 24, left=1)
    linked = f["name"].startswith("loft3_")
    require(
        len({tuple(e["pos"]) for e in f["stimuli"]}) == (3 if linked else 4),
        "switch count",
    )
    samples = []
    start = 0
    for end, stage, _ in frames:
        changes = [
            e for e in tr["entries"] if e["kind"] == "set" and start < e["tick"] <= end
        ]
        require(all(e["pos"][2] == Z for e in changes), "off-plane write")

        def ticks(x, y, state):
            return [
                e["tick"] - start
                for e in changes
                if e["pos"] == [x, y, Z] and e["state"] == state
            ]

        relay = ticks(5, 2, p.observer("up").replace("false", "true"))
        if linked:
            expected = (
                [15, 19, 51, 55, 59, 89, 93, 101, 105, 110, 114]
                if stage == 15
                else [23, 27, 31, 49, 53, 57, 62]
            )
        else:
            expected = [76, 80, 84, 89] if stage == 15 else [26, 30, 34, 58, 62, 66, 71]
        require(relay == expected, "side pulse")
        center = ticks(2, 4, "minecraft:air" if stage == 15 else panel)
        require(center, "center movement")
        samples.append(
            dict(relay=relay, center=center, last=changes[-1]["tick"] - start)
        )
        start = end
    return row | dict(samples=samples)
