"""A single physical input for the eight outer panels. The center stays put."""

from itertools import product
from rig import ORIGINS, PANEL, RING, c, require

STONE = "minecraft:stone"
QUARTZ = "minecraft:quartz_block"
LAMP = "minecraft:redstone_lamp[lit=false]"
DROPPER = "minecraft:dropper[facing=north,triggered=false]"
NOTE = "minecraft:note_block[instrument=harp,note=0,powered=false]"
BULB = "minecraft:waxed_copper_bulb[lit=false,powered=false]"
REPEATER = "minecraft:repeater[delay=1,facing=south,locked=false,powered=true]"
CENTER = (3, 3)
INPUT = (3, 7)


def observer(face):
    return f"minecraft:observer[facing={face},powered=false]"


def piston(face, extended=False):
    return f"minecraft:sticky_piston[extended={str(extended).lower()},facing={face}]"


def grid(closed, west=DROPPER, east=LAMP, panel=STONE):
    frame = {(1, 4), (5, 4), (2, 1), (4, 1)}
    stones = (PANEL | frame) if closed else (RING | {CENTER})
    g = {p: panel for p in stones}
    for x in (2, 3, 4):
        g[x, 6] = piston("down", closed)
        if closed:
            g[x, 5] = "minecraft:piston_head[facing=down,short=false,type=sticky]"
    for x, m, p, inward, outward, receiver in (
        (0, 1, 2, "east", "west", west),
        (6, 5, 4, "west", "east", east),
    ):
        g[m, 5] = observer(inward)
        g[x, 5] = DROPPER
        g[x, 4] = observer("up")
        g[x, 3] = g[x, 2] = piston(inward)
        if receiver:
            g[x, 1] = observer("up")
            g[x, 0] = receiver
            g[m, 0] = observer(outward)
            g[p, 0] = STONE
    g[3, 0] = piston("up")
    return g


def cases(lever):
    for site, mode, delay in product(
        range(2), ("direct", "quartz", "equal", "raised", "remote"), (32, 61)
    ):
        name = f"perimeter_{site}_{mode}_{delay}"
        receiver = DROPPER if mode == "equal" else LAMP
        panel = QUARTZ if mode == "quartz" else STONE
        blocks = {
            (x, y, 0): b for (x, y), b in grid(True, east=receiver, panel=panel).items()
        }
        control = (*INPUT, 0)
        if mode in ("raised", "remote"):
            blocks[control] = STONE
        if mode == "remote":
            blocks[3, 7, 1] = REPEATER
            blocks[3, 6, 1] = blocks[3, 6, 2] = "minecraft:glass"
            control = (3, 7, 2)
        elif mode == "raised":
            control = (3, 7, 1)
        blocks[control] = lever(
            "wall" if mode == "raised" else "floor",
            "south" if control[2] else "east",
            True,
        )
        yield (
            dict(
                format=1,
                id=name + "@r0",
                name=name,
                transform="r0",
                levels=c.STAGES,
                size=[7, 8, control[2] + 1],
                origin=ORIGINS[site],
                margin=3,
                settle=1,
                ticks=6 * delay,
                blocks=sorted([*p, b] for p, b in blocks.items()),
                stimuli=[
                    dict(tick=t, pos=list(control), action="use")
                    for t in range(1, 6 * delay + 1, delay)
                ],
            ),
            [],
        )


def grade(f, frames, tr):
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
    lever = tuple(f["stimuli"][0]["pos"])
    delay = f["ticks"] // 6
    require(
        f["stimuli"]
        == [
            dict(tick=t, pos=list(lever), action="use")
            for t in range(1, 6 * delay + 1, delay)
        ],
        "single input",
    )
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
    require(
        all(1 <= e["tick"] <= f["ticks"] for e in writes)
        and all(a["tick"] <= b["tick"] for a, b in zip(writes, writes[1:])),
        "write order",
    )
    panel = g[(*CENTER, 0)]
    require(
        panel in (STONE, QUARTZ) and all(g.get((*p, 0)) == panel for p in PANEL),
        "initial panels",
    )
    wanted = grid(False, east=g[6, 0, 0], panel=panel)
    expected = {p: b for p, b in initial.items() if p[1] >= 7 or p[2]}
    expected.update({(*p, 0): b for p, b in wanted.items()})
    for p in expected:
        if p == lever or expected[p] == REPEATER:
            expected[p] = expected[p].replace("powered=true", "powered=false")
    # The equal-delay control leaves the lower middle panel in the passage.
    if g[6, 0, 0] == DROPPER:
        expected[3, 2, 0] = expected.pop((3, 1, 0))
    samples = []
    for i in range(6):
        base = i * delay
        changes = [e for e in writes if base < e["tick"] <= base + delay]
        for e in changes:
            p = tuple(e["pos"])
            require(
                all(0 <= a < b for a, b in zip(p, f["size"], strict=True)),
                "write outside box",
            )
            require(p != (*CENTER, 0), "center changed")
            if e["state"] == "minecraft:air":
                g.pop(p, None)
            else:
                g[p] = e["state"]
        require(g == (initial if i % 2 else expected), "perimeter endpoint")
        samples.append(
            dict(
                clear=sum((*p, 0) not in g for p in PANEL),
                frame=sum(g.get((*p, 0)) == panel for p in RING),
                reset=g == initial,
                last=changes[-1]["tick"] - base,
                floor=[
                    e["tick"] - base
                    for e in changes
                    if e["pos"] == [3, 0, 0] and e["state"] == piston("up", True)
                ],
                repeater=[
                    e["tick"] - base for e in changes if "repeater[" in e["state"]
                ],
            )
        )
    return dict(events=len(tr["entries"]), writes=len(writes), samples=samples)
