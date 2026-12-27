"""Screen uniform side pulses against three complete cycles of the eight-wide rig."""

import argparse
from itertools import batched, product
from pathlib import Path

import verify as v
import riser8 as m
from ceiling_search import program
from valve_search import batch, plan


def trial(op=m.FAST_OPEN, cl=m.FAST_CLOSE, closed_first=False):
    closed, opened = m.grids(v.build, v.lever)
    phases = [(program(cl), 80), (program(op), 80)]
    if closed_first:
        return plan(closed, opened, phases[::-1], m.PADS, [8, 9])
    return plan(opened, closed, phases, m.PADS, [8, 9])


def jobs():
    yield "control", ["open"], trial()
    yield "control", ["closed"], trial(closed_first=True)
    for first, second, t0, period in product(
        range(16, 27), range(12, 27), range(2, 6), range(16, 27)
    ):
        lower = [1, 1 + first, 1 + first + second]
        side = [t0 + i * period for i in range(3)]
        if not (-2 <= side[1] - lower[1] <= 7 and 4 <= side[2] - lower[2] <= 12):
            continue
        events = sorted([(t, m.A) for t in lower] + m.pulses(*side))
        if len(dict(events)) == 9:
            yield "opening", [first, second, t0, period], trial(op=events)
    for a, b in product(range(4, 25), repeat=2):
        side = m.pulses(1, 1 + a, 1 + a + b)
        for t in range(a - 3, a + 10):
            if t not in dict(side):
                yield "closing", [a, b, t], trial(cl=sorted(side + [(t, m.A)]))
    for starts in ((3, 25, 47), (3, 25, 29, 47)):
        side = m.pulses(*starts)
        op = sorted(side + [(t, m.A) for t in (1, 21, 37)])
        for t in range(1, 61):
            if t not in dict(side):
                yield "shared", [*starts, t], trial(op, sorted(side + [(t, m.A)]))


def search(stop):
    report = {}
    for group in batched(jobs(), 36):
        v.require(not stop.exists(), "stopped")
        for (kind, key, _), r in zip(
            group, batch([d for _, _, d in group]), strict=True
        ):
            row = report.setdefault(
                kind, dict(attempts=0, matched=[], mismatch=0, escaped=0)
            )
            row["attempts"] += 1
            if r["status"] == "matched":
                v.require(r["checked"] == 6, "incomplete")
                row["matched"].append(key)
            elif r["status"] == "mismatch":
                row["mismatch"] += 1
                if kind == "control":
                    row["initial_failure"] = r
            else:
                v.require(r.get("reason") == "motion outside bounds", str(r))
                row["escaped"] += 1
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    out = parser.parse_args().out
    v.c.dump(out, search(out.parent / "STOP"))
