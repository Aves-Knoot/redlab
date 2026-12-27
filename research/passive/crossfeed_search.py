"""Recheck the ceiling relay, alternate timings and single-control removals."""

import argparse
from itertools import batched, combinations, product
from pathlib import Path
import verify as v
import crossfeed as cf
from probe import batch


def trial(wide, opening=None, closing=None, extra=0, replace=None):
    initial, goal = cf.grids(v.build, v.lever, wide)
    if replace:
        for g in (initial, goal):
            g[(*replace, 0)] = v.STONE

    def cells(g):
        return sorted([x, y, b] for (x, y, z), b in g.items() if "lever[" not in b)

    pads = {cf.T: (3, 6), cf.A: (1, 0), cf.X: (0, 1), cf.F: (6, 5)}
    on = {p for p in pads if "powered=true" in initial[(*p, 0)]}
    ports = [[p, q, p in on] for p, q in pads.items()]
    states = [cells(initial)]
    checks = []
    steps = []
    times = []
    for script, h, target in [
        (cf.OPEN if opening is None else opening, 152, goal),
        (cf.CLOSE if closing is None else closing, 88, initial),
    ]:
        actions = dict(cf.clicks(script))
        for t in range(1, h + extra + 1):
            if t == 1 or t in actions or times[-1] == 40:
                states.append([])
                steps.append([])
                times.append(0)
                if t in actions:
                    p = actions[t]
                    steps[-1].append([p, "-" if p in on else "+"])
                    on.symmetric_difference_update({p})
            times[-1] += 1
        v.require(on == {p for p in pads if "powered=true" in target[(*p, 0)]}, "drift")
        states[-1] = cells(target)
        checks.append(len(steps))
    return dict(
        ports=ports,
        levers={"3,7": "floor", "2,0": "east", "0,0": "ceiling", "6,4": "ceiling"},
        steps=steps,
        durations=times,
        states=states,
        checkpoints=checks,
        cycles=3,
        bounds=[7, 8],
        delay=8,
        pulse=1,
    )


def search(wide, close):
    d = trial(wide)
    mid, end = d["checkpoints"]
    fixed = [(t, p) for t, p in cf.clicks(cf.CLOSE if close else cf.OPEN) if p != cf.F]
    if not close:
        fixed = sorted((7 if p == cf.T else t, p) for t, p in fixed)
    d["route"] = {
        "from": mid if close else 0,
        "to": end if close else mid,
        "controls": [cf.F],
        "fixed": fixed,
        "depth": 6 if close else 14,
        "clocked": 100 if close else 155,
        "limit": 160 if close else 90,
        "beam_seed": 3,
    }
    return d


def variants(wide):
    for extra in [0, 24]:
        yield ["control", extra], trial(wide, extra=extra)
    for pos in [(5, 6), (6, 0), (0, 6), (1, 6), (0, 5), (4, 0)]:
        yield ["stone", *pos], trial(wide, replace=pos)
    for edge, prog in enumerate([cf.OPEN, cf.CLOSE]):
        for k, times in prog.items():
            for a, b in combinations(times, 2):
                pair = [cf.OPEN, cf.CLOSE]
                pair[edge] = prog | {k: [t for t in times if t not in (a, b)]}
                yield ["cut", edge, *k, a, b], trial(wide, *pair)
    for t in range(1, 153):
        program = cf.OPEN | {cf.T: [t]}
        if any(t in times for k, times in program.items() if k != cf.T):
            continue
        yield ["ceiling", t], trial(wide, program)


def floor_trial(close, reverse, lag):
    d = search(1, close)
    a, b = (cf.X, cf.A) if reverse else (cf.A, cf.X)
    fixed = [
        (t, p) for t, p in cf.clicks(cf.CLOSE if close else cf.OPEN) if p not in (a, b)
    ]
    d["route"].update(
        controls=[a],
        delayed=[b, lag],
        fixed=fixed,
        depth=5 if close else 9,
        limit=100,
        beam_seed=1,
        clocked=85 if close else 185,
    )
    return d


def floor_followup(root):
    rows = []
    for close, reverse, lag in product((True, False), (False, True), range(15)):
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        r = batch([floor_trial(close, reverse, lag)])[0]
        v.require(r["status"] in ("reached", "miss"), str(r))
        row = dict(close=close, reverse=reverse, lag=lag, search=r)
        if r["status"] == "reached":
            a, b = (cf.X, cf.A) if reverse else (cf.A, cf.X)
            times = r["clicks"]
            program = (cf.CLOSE if close else cf.OPEN) | {
                a: times,
                b: [t + lag for t in times],
            }
            orders = [t for ts in program.values() for t in ts]
            if len(set(orders)) != len(orders):
                row["replay"] = "coincident"
            else:
                pair = [cf.OPEN, cf.CLOSE]
                pair[int(close)] = program
                row["replay"] = batch([trial(1, *pair, extra=e) for e in (0, 24)])
        rows.append(row)
    return rows


def run(root):
    root.mkdir(parents=True)
    report = []
    for wide in (0, 1):
        rows = []
        for group in batched(variants(wide), 20):
            if (root / "STOP").exists():
                raise SystemExit("STOP")
            for (key, _), r in zip(group, batch([d for _, d in group]), strict=True):
                status = r["status"]
                if r.get("reason") == "motion outside bounds":
                    status = "escaped"
                v.require(status in ("matched", "mismatch", "escaped"), str(r))
                if status == "matched":
                    v.require(r["checked"] == 6, "incomplete")
                rows.append([*key, status])
        routes = []
        for close in (False, True):
            if (root / "STOP").exists():
                raise SystemExit("STOP")
            r = batch([search(wide, close)])[0]
            v.require(r["status"] in ("reached", "miss"), str(r))
            routes.append(r)
        report.append(dict(wide=wide, tests=rows, routes=routes))
        print(
            wide, len(rows), sum(r[-1] == "matched" for r in rows), routes, flush=True
        )
    v.c.dump(root / "report.json", dict(layouts=report, floor=floor_followup(root)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    run(parser.parse_args().root)
