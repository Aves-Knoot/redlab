"""Replay the seven-square fixture, then test fewer and mistimed clicks."""

from itertools import combinations, batched, product
import argparse
from pathlib import Path

import verify as v
import shuttle as sh
from probe import batch


def replay(opening=sh.OPEN, closing=sh.CLOSE, extra=0, linked_ports=()):
    closed, opened = sh.grids(v.build, v.lever)
    pads = {sh.A: (1, 0), sh.B: (0, 6), sh.E: (5, 5), sh.F: (6, 5), sh.X: (0, 1)}
    levers = {
        "2,0": "east",
        "0,5": "ceiling",
        "5,6": "floor",
        "6,4": "ceiling",
        "0,0": "ceiling",
    }

    def powered(g):
        return {p[:2] for p, b in g.items() if "lever[" in b and "powered=true" in b}

    def cells(g):
        return sorted([x, y, b] for (x, y, z), b in g.items() if "lever[" not in b)

    on = powered(closed)
    ports = [[p, pad, p in on] for p, pad in pads.items()]
    steps, states, checks, durations = [], [cells(closed)], [], []
    for program, length, target in [(opening, 144, opened), (closing, 64, closed)]:
        events = dict(program)
        v.require(len(events) == len(program), "coincident clicks")
        times = sorted({1, *events})
        for t, end in zip(times, times[1:] + [length + extra + 1], strict=True):
            step = []
            if t in events:
                p = events[t]
                for q in linked_ports if p in linked_ports else (p,):
                    step.append([q, "-" if q in on else "+"])
                    on.symmetric_difference_update({q})
            n = end - t
            v.require(n > 0, "invalid time")
            while n:
                durations.append(min(n, 40))
                steps.append(step)
                states.append([])
                n -= durations[-1]
                step = []
        v.require(on == powered(target), "switch drift")
        states[-1] = cells(target)
        checks.append(len(steps))
    return dict(
        ports=ports,
        levers=levers,
        steps=steps,
        states=states,
        checkpoints=checks,
        durations=durations,
        cycles=3,
        bounds=[7, 7],
        delay=8,
        pulse=1,
    )


def cuts():
    for index, program in enumerate((sh.OPEN, sh.CLOSE)):
        for a, b in combinations(program, 2):
            if a[1] == b[1]:
                pair = [sh.OPEN, sh.CLOSE]
                pair[index] = [e for e in program if e not in (a, b)]
                yield (index, a[0], b[0]), replay(*pair)


def vary():
    for t, p in sh.OPEN:
        for k in range(max(t - 8, 1), t + 9):
            if k in dict(sh.OPEN):
                continue
            yield (t, k), replay(sorted([(k if j == t else j, q) for j, q in sh.OPEN]))


def route(keys, close, cap):
    d = replay()
    ports = [getattr(sh, k) for k in keys]
    mid, end = d["checkpoints"]
    d["route"] = {
        "from": mid if close else 0,
        "to": end if close else mid,
        "controls": ports,
        "linked": len(keys) > 1,
        "fixed": [
            (t, p) for t, p in (sh.CLOSE if close else sh.OPEN) if p not in ports
        ],
        "clocked": 64 if close else 144,
        "depth": cap,
        "beam_seed": 1,
        "limit": 120 if len(keys) > 1 else 160,
    }
    return d


def linked(order, opening, closing, extra=0):
    ports = [getattr(sh, k) for k in order]

    def program(events, times):
        fixed = [(t, p) for t, p in events if p not in ports]
        # The first port represents both levers on this tick.
        return sorted(fixed + [(t, ports[0]) for t in times])

    return replay(program(sh.OPEN, opening), program(sh.CLOSE, closing), extra, ports)


def compare(root):
    results = {}
    for key, close, limit in [
        ("X", False, 1),
        ("A", False, 3),
        ("E", False, 1),
        ("F", False, 4),
        ("F", True, 4),
        ("BE", False, 3),
        ("BE", True, 1),
    ]:
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        row = batch([route(key, close, limit)])[0]
        v.require(row["status"] in ("miss", "reached"), "route error")
        results[key + ("_close" if close else "_open")] = row
    tests = [
        linked(
            order, results["BE_open"]["clicks"], results["BE_close"]["clicks"], extra
        )
        for order, extra in product(("BE", "EB"), (0, 24))
    ]
    results["replays"] = batch(tests)
    v.require(
        all(row.get("checked") == 6 for row in results["replays"]), "linked replay"
    )
    return results


def run(root):
    root.mkdir(parents=True)

    def screen(jobs):
        summary = {"matched": [], "mismatch": [], "escaped": []}
        for group in batched(jobs, 16):
            if (root / "STOP").exists():
                raise SystemExit("STOP")
            rows = batch([d for key, d in group])
            for (key, d), row in zip(group, rows, strict=True):
                if row.get("reason") == "motion outside bounds":
                    label = "escaped"
                else:
                    label = row["status"]
                    v.require(label in ("matched", "mismatch"), str(row))
                summary[label].append(key)
        return summary

    controls = batch([replay(extra=n) for n in (0, 24)])
    v.require(all(r.get("checked") == 6 for r in controls), "control failed")
    report = dict(
        controls=controls,
        cuts=screen(cuts()),
        timing=screen(vary()),
        routes=compare(root),
    )
    v.c.dump(root / "report.json", report)
    for key in ("cuts", "timing"):
        print(key, {k: len(items) for k, items in report[key].items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    run(parser.parse_args().root)
