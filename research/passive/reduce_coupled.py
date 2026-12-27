"""Remove pairs of clicks or entire switches from the integrated schedule."""

import argparse
from collections import Counter
from itertools import batched, combinations, groupby
from pathlib import Path

import verify as v
from verify import coupled as q
from probe import batch

KEYS = "FHK"
POS = {k: q.h.CONTROLS[k][:2] for k in KEYS}
NAME = {p: k for k, p in POS.items()}


def fixture():
    f, frames = q.build(v.lever, 0, 8, 10)
    return [
        (e["tick"], NAME[tuple(e["pos"][:2])])
        for e in f["stimuli"]
        if e["tick"] <= frames[1][0]
    ]


def make(events, cycles=3):
    f, frames = q.build(v.lever, 0, 8, 10)

    def cells(g):
        return sorted(
            [x, y, b]
            for (x, y, z), b in g.items()
            if not b.startswith("minecraft:lever[")
        )

    levers, ports = {}, []
    for k in KEYS:
        x, y, face, _ = q.h.CONTROLS[k]
        v.require(face == "ceiling", "lever mount")
        levers[f"{x},{y}"] = face
        ports.append([[x, y], [x, y + 1], k == "K"])
    closed = cells(frames[1][-1])
    d = dict(
        states=[closed],
        steps=[],
        durations=[],
        ports=ports,
        levers=levers,
        checkpoints=[],
        cycles=cycles,
        pulse=1,
        delay=8,
        bounds=f["size"][:2],
    )
    active = {"K"}
    grouped = {t: [k for _, k in g] for t, g in groupby(events, key=lambda e: e[0])}
    for t in range(1, frames[1][0] + 1):
        step = []
        for k in grouped.get(t, []):
            step.append([POS[k], "-" if k in active else "+"])
            active.symmetric_difference_update({k})
        d["steps"].append(step)
        d["durations"].append(1)
        d["states"].append([])
    d["checkpoints"] = [t for t, i, g in frames[:2]]
    for t, _, g in frames[:2]:
        d["states"][t] = cells(g)
    return d


def run(root):
    root.mkdir(parents=True)
    events = fixture()
    v.require(batch([make(events)])[0]["status"] == "matched", "replay")
    omissions = batch([make([e for e in events if e[1] != k]) for k in KEYS])
    rounds = []
    while True:
        options = [
            (i, j)
            for i, j in combinations(range(len(events)), 2)
            if events[i][1] == events[j][1]
        ]
        counts = Counter()
        wins = []
        for chunk in batched(options, 20):
            if (root / "STOP").exists():
                raise SystemExit("STOP")
            results = batch(
                [
                    make([e for n, e in enumerate(events) if n not in pair])
                    for pair in chunk
                ]
            )
            for (i, j), r in zip(chunk, results, strict=True):
                k = r["status"]
                if k == "matched":
                    wins.append([events[i], events[j]])
                elif k == "mismatch":
                    k += f"_{r['stage']}"
                elif r.get("reason") == "motion outside bounds":
                    k = "escape"
                else:
                    raise ValueError(r)
                counts[k] += 1
        rounds.append(dict(counts=dict(counts), wins=wins))
        if not wins:
            break
        events = [e for e in events if e not in wins[0]]
    v.c.dump(
        root / "cuts.json",
        dict(omissions=dict(zip(KEYS, omissions)), rounds=rounds, events=events),
    )
    return rounds


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    print([r["counts"] for r in run(p.parse_args().out)])
