"""Drive the lower stack from a repeater with whole redstone tick intervals."""

from itertools import product

import coupled as q
from rig import require

OPEN = [1, 3, 7, 9, 11, 15, 21, 27, 33, 35, 37, 41]
CLOSE = [1, 3, 5, 7, 9, 11, 13, 17]
SHARED = [1, 5, 9, 11, 15, 17, 19, 23, 29, 33, 37, 39, 41, 45]
BINARY = [1, 5, 7, 9, 13, 15, 19, 21, 23, 27, 31, 33, 35, 37, 41, 45, 49, 51, 53, 57]
PROGRAMS = {
    "split": (OPEN, CLOSE),
    "shared": (SHARED, SHARED),
    "binary": (BINARY, BINARY),
}
RELAY = "minecraft:" + q.REPEATER.replace("powered=false", "powered=true")
NOTE = "minecraft:" + q.BASE[5, 1]
STONE = "minecraft:stone"


def build(lever, site, key, wait):
    name = f"cadence_{key}_{site}_{wait}"

    def grid(rows):
        g = q.grid(rows, lever)
        g[6, 1, 0] = lever("floor", "east", True)
        g[5, 1, 0] = RELAY
        g[4, 0, 0] = NOTE
        g[5, 0, 0] = g[6, 0, 0] = STONE
        return g

    closed, opened = map(grid, [q.h.CLOSED, q.h.OPEN])
    events = []
    frames = []
    t = 1
    for _ in range(3):
        for seq, low, stage, target in [
            (q.TOP_OPEN, PROGRAMS[key][0], 15, opened),
            (q.TOP_CLOSE, PROGRAMS[key][1], 24, closed),
        ]:
            for changes, n in q.h.steps(seq, 8):
                for k, op in changes:
                    pos = list(q.h.CONTROLS[k][:2]) + [0]
                    events.append(dict(tick=t, pos=pos, action="use"))
                    if op == "!":
                        events.append(dict(tick=t + 1, pos=pos, action="use"))
                t += n
            for tick in low:
                events.append(dict(tick=t + tick - 1, pos=[6, 1, 0], action="use"))
            t += low[-1] - 1 + wait
            frames.append((t - 1, stage, target.copy()))
    return dict(
        format=1,
        id=name + "@r0",
        name=name,
        transform="r0",
        levels=q.c.STAGES,
        size=[7, 9, 1],
        origin=q.ORIGINS[site],
        margin=3,
        settle=1,
        ticks=t - 1,
        blocks=sorted([*p, b] for p, b in closed.items()),
        stimuli=events,
    ), frames


def cases(lever):
    for site, key, wait in product(range(2), PROGRAMS, (20, 40)):
        yield build(lever, site, key, wait)


def edges(f, tr):
    uses = [e["tick"] for e in f["stimuli"] if e["pos"] == [6, 1, 0]]
    outputs = [
        (e["tick"], e["state"])
        for e in tr["entries"]
        if e["kind"] == "set" and e["pos"] == [5, 1, 0]
    ]
    require(
        outputs
        == [
            (t + 1, RELAY if i % 2 else RELAY.replace("powered=true", "powered=false"))
            for i, t in enumerate(uses)
        ],
        "lower repeater waveform",
    )
    return len(outputs)
