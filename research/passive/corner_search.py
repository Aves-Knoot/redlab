"""Recover the closing pulses and replay the full seven-by-seven exchange."""

import argparse
from itertools import batched, combinations, product
from pathlib import Path
import verify as v
from probe import batch
import corner as c


def replay(opening=c.OPEN, closing=c.CLOSE, extra=0):
    initial, opened = c.grids(v.build, v.lever)

    def cells(g):
        return sorted([x, y, b] for (x, y, z), b in g.items() if "lever[" not in b)

    on = {p[:2] for p, b in initial.items() if "lever[" in b and "powered=true" in b}
    ports = []
    levers = {}
    for x, y in [c.A, c.B, c.C, c.E, c.F]:
        floor = (x, y) == c.E
        ports.append([(x, y), (x, y - 1 if floor else y + 1), (x, y) in on])
        levers[f"{x},{y}"] = "floor" if floor else "ceiling"
    states = [cells(initial)]
    checks = []
    steps = []
    durations = []
    for program, deadline, grid in [
        (opening, 96 + extra, opened),
        (closing, 56 + extra, initial),
    ]:
        times = sorted({1, *[t for t, p in program]})
        for t, end in zip(times, times[1:] + [deadline + 1], strict=True):
            step = []
            for k, p in program:
                if k == t:
                    step.append([p, "-" if p in on else "+"])
                    on.symmetric_difference_update({p})
            n = end - t
            v.require(n > 0, "invalid interval")
            while n:
                steps.append(step)
                durations.append(min(n, 40))
                states.append([])
                n -= durations[-1]
                step = []
        checks.append(len(steps))
        states[-1] = cells(grid)
        v.require(
            on
            == {
                p[:2] for p, b in grid.items() if "lever[" in b and "powered=true" in b
            },
            "switch drift",
        )
    return dict(
        steps=steps,
        states=states,
        durations=durations,
        checkpoints=checks,
        ports=ports,
        levers=levers,
        bounds=[7, 8],
        cycles=3,
        pulse=1,
        delay=8,
    )


def route(close=True, control=c.F, limit=430, depth=16):
    d = replay()
    events = c.CLOSE if close else c.OPEN
    mid = d["checkpoints"][0]
    d["route"] = {
        "from": mid if close else 0,
        "to": len(d["steps"]) if close else mid,
        "depth": depth,
        "limit": limit,
        "controls": [control],
        "clocked": 66 if close else 100,
        "fixed": [(t, p) for t, p in events if p != control],
    }
    return d


def shorter(e, b, a, cap):
    d = route(depth=cap, limit=405)
    d["route"].update(fixed=sorted([(e, c.E), (b, c.B), (a, c.A)]), clocked=40)
    return d


def cuts():
    for i, program in enumerate((c.OPEN, c.CLOSE)):
        for a, b in combinations(program, 2):
            if a[1] == b[1]:
                programs = [c.OPEN, c.CLOSE]
                programs[i] = [e for e in program if e != a and e != b]
                yield replay(*programs)


def run(root):
    root.mkdir(parents=True)

    def check(jobs):
        for part in batched(jobs, 16):
            if (root / "STOP").exists():
                raise SystemExit("STOP")
            rows = batch(part)
            v.require(len(rows) == len(part), "missing result")
            yield from rows

    original = route()
    # The discovery run included an extra pair on A before the last toggle.
    original["route"]["fixed"] = [(9, c.E), (41, c.B), (41, c.A), (42, c.A), (49, c.A)]
    r = next(check([original]))
    v.require(r.get("clicks") == [t for t, p in c.CLOSE if p == c.F], "closing program")
    signals = {}
    for close, program in [(False, c.OPEN), (True, c.CLOSE)]:
        for key in "ABCEF":
            p = getattr(c, key)
            cap = sum(q == p for t, q in program) - 1
            if cap > 0:
                result = next(check([route(close, p, 405, cap)]))
                v.require(result["status"] in ("miss", "reached"), "invalid search")
                signals[("close_" if close else "open_") + key] = result
    settings = list(
        dict.fromkeys(
            (e, b, a)
            for e, a in product([1, 2, 4, 6, 9, 12], [1, 4, 7, 10, 14, 18, 22, 26])
            for b in [1, a, a + 3, a - 3]
            if b > 0
        )
    )
    retiming = []
    for cap in [4, 6]:
        rows = list(check(shorter(*s, cap) for s in settings))
        no_overlap = []
        for (e, b, a), row in zip(settings, rows, strict=True):
            v.require(row["status"] in ("miss", "reached"), "retiming search error")
            if row["status"] == "reached":
                es = sorted(
                    [(e, c.E), (b, c.B), (a, c.A)] + [(t, c.F) for t in row["clicks"]]
                )
                if len({t for t, p in es}) == len(es):
                    no_overlap.append(es)
        valid = [
            es
            for es, hit in zip(
                no_overlap, check(replay(closing=es) for es in no_overlap), strict=True
            )
            if hit.get("checked") == 6
        ]
        best = min(valid, key=lambda es: es[-1][0], default=None)
        retiming.append(
            dict(
                cap=cap,
                settings=len(settings),
                reached=sum(row["status"] == "reached" for row in rows),
                evaluations=sum(row["evaluations"] for row in rows),
                distinct_ticks=len(no_overlap),
                passed=len(valid),
                best=best,
            )
        )
    v.require(best == c.SHORT, "short program drift")
    controls = list(
        check(
            [
                replay(closing=cl, extra=n)
                for cl, n in product((c.CLOSE, c.SHORT), (0, 24))
            ]
        )
    )
    v.require(all(c.get("checked") == 6 for c in controls), "continuous replay")
    removed = list(check(cuts()))
    v.require(
        all(
            row["status"] in ("mismatch", "matched")
            or row.get("reason") == "motion outside bounds"
            for row in removed
        ),
        "unexpected deletion failure",
    )
    summary = dict(
        closing=r,
        retiming=retiming,
        fewer=signals,
        controls=controls,
        deletions=len(removed),
        passes=sum(row.get("checked") == 6 for row in removed),
    )
    v.c.dump(root / "report.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    run(parser.parse_args().root)
