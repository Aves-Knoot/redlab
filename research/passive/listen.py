"""Replace the upper left lever with a vibration sensor in the 54-cell rig."""

from itertools import product
import coupled as q
from rig import c, require, ORIGINS
from one_input import TUNED

PROGRAM = [
    [4, 41, 45, 49, 62, 67, 76, 77, 98, 101, 113, 126],
    [6, 9, 11, 15, 19, 23, 27, 28, 30, 33],
    [18, 24, 26, 29, 41, 43, 47, 49],
    [1, 3, 8, 9, 12, 14],
]


def grid(rows, lever):
    g = q.grid(rows, lever)
    g[0, 7, 0] = "minecraft:" + TUNED
    return g


def build(lever, site, wait):
    name = f"listen_{site}_{wait}"
    initial = grid(q.h.CLOSED, lever)
    opened = grid(q.h.OPEN, lever)
    events = []
    frames = []
    base = 0
    for _ in range(3):
        for (high, low), stage, goal in [
            (PROGRAM[:2], 15, opened),
            (PROGRAM[2:], 24, initial),
        ]:
            require(
                not set(high) & set(low)
                and all(len(s) % 2 == 0 and s == sorted(set(s)) for s in (high, low)),
                "overlap or drift",
            )
            for tick in sorted(high + low):
                key = "H" if tick in high else "K"
                pos = list(q.h.CONTROLS[key][:2]) + [0]
                events.append(dict(tick=base + tick, pos=pos, action="use"))
            base += max(high + low) + wait - 1
            frames.append((base, stage, goal.copy()))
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
        ticks=base,
        blocks=sorted([*p, b] for p, b in initial.items()),
        stimuli=events,
    ), frames


def cases(lever):
    for site, wait in product(range(2), (40, 80)):
        yield build(lever, site, wait)


def stray_cases(lever):
    for site, shield in product(range(2), ("air", "stone", "white_wool")):
        f, _ = build(lever, site, 40)
        name = f"stray_{site}_{shield}"
        f.update(name=name, id=name + "@r0", size=[6, 9, 5], ticks=240)
        f["blocks"].extend(
            [[0, 7, 3, lever("wall", "north", False)], [0, 7, 4, "minecraft:stone"]]
        )
        if shield != "air":
            f["blocks"].append([0, 7, 1, "minecraft:" + shield])
        f["blocks"].sort()
        f["stimuli"] = [dict(tick=t, pos=[0, 7, 3], action="use") for t in (1, 121)]
        yield f, []


def stray_score(f, java, sim):
    import returning

    row = returning.compare(f, java, sim)
    for key, tr in (("java", java), ("simulation", sim)):
        writes = [e for e in tr["entries"] if e["kind"] == "set" and e["pos"][2] == 0]
        require(not any("lever[" in e["state"] for e in writes), "door input changed")
        row[key]["door_writes"] = len(writes)
        row[key]["sensor_activations"] = [
            e["tick"]
            for e in writes
            if e["pos"] == [0, 7, 0] and "phase=active" in e["state"]
        ]
    return row
