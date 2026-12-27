"""Test sensor selection, redundant clicks and the window for the final stroke."""

import argparse
from itertools import batched, combinations, product
from pathlib import Path
import verify as v
import valve
from crossfeed import A, T, F, clicks
from one_input import TUNED
from probe import batch


def trial(op, cl, extra=0, sensor=None):
    closed, goal = valve.grids(v.build, v.lever)
    if sensor:
        for g in (closed, goal):
            g[0, 1, 0] = sensor
    return plan(
        closed,
        goal,
        [(op, 216 + extra), (cl, 80 + extra)],
        {A: ((1, 0), "east"), T: ((3, 6), "floor"), F: ((6, 5), "ceiling")},
        [7, 8],
    )


def plan(closed, goal, programs, pads, bounds):
    def powered(g):
        return {q for q in pads if "powered=true" in g[(*q, 0)]}

    def cells(g):
        return sorted([x, y, s] for (x, y, z), s in g.items() if (x, y) not in pads)

    on = powered(closed)
    ports = [[q, b, q in on] for q, (b, _) in pads.items()]
    states = [cells(closed)]
    steps = []
    times = []
    checks = []
    for (pg, h), target in zip(programs, (goal, closed), strict=True):
        actions = dict(clicks(pg))
        changes = sorted({1, *actions, h + 1})
        for t, end in zip(changes, changes[1:]):
            v.require(1 <= t <= h and end <= h + 1, "outside horizon")
            stage = []
            if t in actions:
                q = actions[t]
                stage.append([q, "-" if q in on else "+"])
                on.symmetric_difference_update({q})
            while t < end:
                dt = min(40, end - t)
                times.append(dt)
                steps.append(stage)
                states.append([])
                t += dt
                stage = []
        v.require(on == powered(target), "switch drift")
        states[-1] = cells(target)
        checks.append(len(steps))
    return dict(
        states=states,
        steps=steps,
        checkpoints=checks,
        durations=times,
        ports=ports,
        levers={f"{x},{y}": face for (x, y), (_, face) in pads.items()},
        cycles=3,
        bounds=bounds,
        delay=8,
        pulse=1,
    )


def trials():
    op = valve.opening()
    cl = valve.CLOSE
    for last, extra in product((189, 194), (0, 32)):
        yield ("control", last, extra), trial(valve.opening(last), cl, extra)
    for name, s in [("stone", v.STONE), ("calibrated", "minecraft:" + TUNED)]:
        yield ("sensor", name), trial(op, cl, sensor=s)
    for width, last in product((1, 2, 3, 4, 6), range(184, 201)):
        yield ("window", width, last), trial(valve.opening(last, width), cl)
    for edge, pg in enumerate((op, cl)):
        for key, times in pg.items():
            for x, y in combinations(times, 2):
                pair = [op, cl]
                pair[edge] = pg | {key: [t for t in times if t not in (x, y)]}
                yield ("remove", edge, *key, x, y), trial(*pair)


def screen(root, jobs):
    out = {}
    for group in batched(jobs, 16):
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        results = batch([d for _, d in group])
        for ((kind, *key), _), r in zip(group, results, strict=True):
            status = r["status"]
            if r.get("reason") == "motion outside bounds":
                status = "escaped"
            v.require(status in ("mismatch", "matched", "escaped"), str(r))
            if status == "matched":
                v.require(r.get("checked") == 6, "partial")
            out.setdefault(kind, {}).setdefault(status, []).append(key)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    root.mkdir(parents=True)
    report = screen(root, trials())
    v.c.dump(root / "report.json", report)
    for kind, row in report.items():
        print(kind, {k: len(items) for k, items in row.items()})
