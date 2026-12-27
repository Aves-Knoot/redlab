"""Search serialized floor motions and test the two horizontal drives independently."""

import argparse
from collections import deque
from itertools import product
from pathlib import Path
import subprocess
import verify as v
from rig import advance
import ferry
import perimeter as p

BASE = {(0, 2): "e", (5, 2): "w", (2, 0): "u", **{(x, 1): "u" for x in range(1, 5)}}
OPEN = BASE | {(x, 2): "#" for x in (1, 2, 3)} | {(4, 3): "#"}
CLOSED = BASE | {(x, 3): "#" for x in (1, 2, 3)} | {(2, 4): "#"}
BOUNDS = OPEN.keys() | CLOSED.keys() | {(4, 2)}


def solve(start, goal, stop):
    queue = deque([(start, [])])
    seen = {frozenset(start.items())}
    controls = sorted(BASE.keys() | {(2, 2)})
    while queue:
        if stop.exists():
            raise SystemExit("STOP")
        g, seq = queue.popleft()
        if g == goal:
            return dict(states=len(seen), actions=seq)
        for x, y in controls:
            b = g.get((x, y), ".")
            if b in ".#*":
                continue
            for op in "-" if b.isupper() else "+!":
                # An ordinary piston never pulls a block. Use the pulse
                # action for its only useful stroke in the serialized model.
                if (x, y) == (5, 2) and op != "!":
                    continue
                move = (x, y, op)
                new = advance(g, move, BOUNDS)
                if new is None:
                    continue
                key = frozenset(new.items())
                if key in seen:
                    continue
                seen.add(key)
                v.require(len(seen) <= 100000, "floor budget")
                queue.append((new, seq + [move]))
    raise ValueError("no solution")


def trials():
    for spacing in range(4, 11):
        for name, b in [
            ("observer", p.observer("east")),
            ("lamp", p.LAMP),
            ("dropper", p.DROPPER),
            ("stone", p.STONE),
        ]:
            yield (
                f"west_{name}_{spacing}",
                ferry.automatic(v.lever, 0, p.STONE, spacing, b),
            )
    for spacing, (pt, state) in product(
        (4, 8),
        [((5, 3, 1), p.STONE), ((0, 1, 1), p.STONE), ((5, 2, 1), p.piston("west"))],
    ):
        f, fr = ferry.case(v.lever, 0, p.STONE, spacing)
        for _, _, g in fr:
            g[pt] = state
        f["blocks"] = sorted([*k, b] for k, b in fr[-1][2].items())
        yield f"change_{pt[0]}_{pt[1]}_{spacing}", (f, fr)


def result(f, frames, tr):
    v.require(
        "unsupported" not in tr and sorted(tr["initial"]) == f["blocks"], "initial"
    )
    grid = {tuple(b[:3]): b[3] for b in f["blocks"]}
    it = iter(frames)
    point = next(it)
    for e in tr["entries"] + [dict(kind="end", tick=f["ticks"] + 1)]:
        while point and point[0] < e["tick"]:
            t, _, goal = point
            if goal != grid:
                return dict(
                    miss=t,
                    diff=[
                        k
                        for k in sorted(grid.keys() | goal.keys())
                        if grid.get(k) != goal.get(k)
                    ],
                )
            point = next(it, None)
        if e["kind"] == "set":
            q = tuple(e["pos"])
            if not all(0 <= a < b for a, b in zip(q, f["size"], strict=True)):
                return dict(escape=e["tick"])
            if e["state"] == v.AIR:
                grid.pop(q, None)
            else:
                grid[q] = e["state"]
    v.require(point is None, "missing deadline")
    return dict(matched=len(frames))


def run(root):
    stop = root / "STOP"
    report = dict(
        opening=solve(CLOSED, OPEN, stop), closing=solve(OPEN, CLOSED, stop), screen={}
    )
    inputs = root / "inputs"
    inputs.mkdir(parents=True)
    jobs = dict(trials())
    for name, (f, _) in jobs.items():
        f.update(id=name + "@r0", name=name)
        v.c.dump(inputs / (name + ".json"), f)
    if stop.exists():
        raise SystemExit("STOP")
    subprocess.run(
        [v.BINARY.with_name("control_trace"), inputs, root / "traces"], check=True
    )
    for name, (f, fr) in jobs.items():
        if stop.exists():
            raise SystemExit("STOP")
        tr = v.c.read(root / "traces" / (name + ".json"))
        report["screen"][name] = result(f, fr, tr)
    v.c.dump(root / "report.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
