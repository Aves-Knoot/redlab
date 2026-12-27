"""Search for dispensable inputs in the 54-cell, six-lever schedule."""

import argparse
from pathlib import Path
from copy import deepcopy
import verify as v
from verify import handoff as h
from probe import batch


def program():
    def cells(rows):
        g = h.grid(rows, v.lever, True)
        return sorted(
            [x, y, b]
            for (x, y, z), b in g.items()
            if not b.startswith("minecraft:lever[")
        )

    keys = "FRHLZK"
    levers = {}
    ports = []
    for key in keys:
        x, y, face, side = h.CONTROLS[key]
        mount = side if face == "wall" else face
        dx, dy = {"west": (1, 0), "east": (-1, 0), "floor": (0, -1), "ceiling": (0, 1)}[
            mount
        ]
        levers[f"{x},{y}"] = mount
        ports.append([[x, y], [x + dx, y + dy], key == "K"])
    closed = cells(h.CLOSED)
    d = dict(
        states=[closed],
        steps=[],
        durations=[],
        ports=ports,
        levers=levers,
        checkpoints=[],
        cycles=3,
        pulse=1,
        delay=8,
        bounds=[6, 9],
    )
    for seq, final in [(h.REDUCED_OPEN, cells(h.OPEN)), (h.REDUCED_CLOSE, closed)]:
        for actions, ticks in h.steps(seq, 8):
            d["steps"].append([[list(h.CONTROLS[k][:2]), op] for k, op in actions])
            d["durations"].append(ticks)
            d["states"].append([])
        d["checkpoints"].append(len(d["steps"]))
        d["states"][-1] = final
    return d


def omit(d):
    for k in "FRHLZK":
        p = list(h.CONTROLS[k][:2])
        yield k, dict(d, steps=[[a for a in row if a[0] != p] for row in d["steps"]])


def edits(d):
    for k in "FRHLZK":
        p = list(h.CONTROLS[k][:2])
        observed = [
            (i, op) for i, row in enumerate(d["steps"]) for q, op in row if q == p
        ]
        for i, op in observed:
            if op == "!":
                yield k, [i]
        edges = [i for i, op in observed if op != "!"]
        for i, j in zip(edges, edges[1:]):
            if all(op != "!" for t, op in observed if i < t < j):
                yield k, [i, j]


def strip(d, edit):
    k, rows = edit
    v2 = deepcopy(d)
    for i in rows:
        v2["steps"][i] = [a for a in v2["steps"][i] if tuple(a[0]) != h.CONTROLS[k][:2]]
    return v2


def run():
    d = program()
    v.require(batch([d])[0]["status"] == "matched", "baseline")
    keys, jobs = zip(*omit(d))
    results = dict(zip(keys, batch(jobs), strict=True))
    rounds = []
    while True:
        options = list(edits(d))
        if not options:
            break
        trials = [strip(d, e) for e in options]
        outcome = batch(trials)
        passed = [i for i, z in enumerate(outcome) if z["status"] == "matched"]
        rounds.append(dict(options=options, results=outcome, passed=passed))
        if not passed:
            break
        d = trials[passed[0]]
    return dict(
        omissions=results,
        rounds=rounds,
        remaining_clicks=sum(
            2 if op == "!" else 1 for row in d["steps"] for _, op in row
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    result = run()
    v.c.dump(args.out, result)
    print(
        result["remaining_clicks"],
        [(len(r["options"]), r["passed"]) for r in result["rounds"]],
    )
