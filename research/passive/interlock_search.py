"""Recheck sensor-free timing, pulse geometry and component substitutions."""

import argparse
from itertools import batched, combinations, product
from pathlib import Path

import verify as v
import flight
import interlock
import landing
import stagger
from ceiling_search import program
from valve_search import batch, plan


def trial(module, opening=None, closing=None, grids=None):
    base = stagger if module is landing else module
    build = landing.trimmed if module is landing else module.grids
    return plan(
        *(grids if grids is not None else build(v.build, v.lever)),
        [
            (program(module.OPEN if opening is None else opening), 96),
            (
                program(base.CLOSE if closing is None else closing),
                40 if base is stagger else 32,
            ),
        ],
        base.PADS,
        [{interlock: 7, flight: 9, stagger: 11}[base], 9],
    )


def removals(module):
    for edge, events in enumerate([module.OPEN, module.CLOSE]):
        for a, b in combinations(events, 2):
            if a[1] != b[1]:
                continue
            pair = [module.OPEN, module.CLOSE]
            pair[edge] = [e for e in events if e not in (a, b)]
            yield (
                module.__name__ + "_remove",
                [edge, *a[1], a[0], b[0]],
                trial(module, *pair),
            )


def copies():
    for delay in range(1, 31):
        pair = []
        for events in [interlock.OPEN, interlock.CLOSE]:
            copy = [(t, q) for t, q in events if q != interlock.T]
            copy.extend((t + delay, interlock.T) for t, q in events if q == interlock.A)
            pair.append(sorted(copy))
        if (
            any(len(dict(row)) != len(row) for row in pair)
            or pair[0][-1][0] > 96
            or pair[1][-1][0] > 32
        ):
            continue
        yield "copy", [delay], trial(interlock, *pair)


def pulses():
    for i, offset, width in product(range(3), range(-5, 16), range(1, 10)):
        pg = program(flight.OPEN)
        start = pg[flight.A][i] + offset
        pg[flight.F][2 * i : 2 * i + 2] = [start, start + width]
        opening = sorted((t, q) for q, ts in pg.items() for t in ts)
        if len(dict(opening)) == 9 and 0 < opening[0][0] and opening[-1][0] <= 96:
            yield f"pulse_{i + 1}", [offset, width], trial(flight, opening)


def regular():
    for d, e, gap in product(range(16, 26), range(12, 26), (4, 6)):
        events = [(t, stagger.A) for t in (1, d + 1, d + e + 1)]
        events.extend((t, stagger.F) for t in (2, d + 4, 2 * d + 6))
        if len(dict(events)) != 6:
            continue
        closing = stagger.CLOSE[:-1] + [(5 + gap, stagger.F)]
        yield "regular", [d, e, gap], trial(landing, sorted(events), closing)


def jobs():
    for m in (interlock, flight, stagger, landing):
        yield "control", [m.__name__], trial(m)
        if m is not landing:
            yield from removals(m)
    yield from copies()
    yield from pulses()
    yield from regular()
    for x, y in ((8, 6), (9, 6), (10, 6), (3, 6), (6, 8)):
        for state in (None, "minecraft:stone", "minecraft:glass"):
            if state is None and (x, y) == (10, 6):
                continue
            grids = stagger.grids(v.build, v.lever)
            for grid in grids:
                if state is None:
                    del grid[x, y, 0]
                else:
                    grid[x, y, 0] = state
            yield "substitute", [x, y, state], trial(stagger, grids=grids)


def search(stop):
    report = {}
    for group in batched(jobs(), 24):
        v.require(not stop.exists(), "stopped")
        for (kind, key, _), r in zip(
            group, batch([d for _, _, d in group]), strict=True
        ):
            row = report.setdefault(
                kind, dict(attempts=0, matched=[], mismatch=0, escaped=[])
            )
            row["attempts"] += 1
            if r["status"] == "matched":
                v.require(r["checked"] == 6, "incomplete replay")
                row["matched"].append(key)
            elif r["status"] == "mismatch":
                row["mismatch"] += 1
            else:
                v.require(r.get("reason") == "motion outside bounds", str(r))
                row["escaped"].append(key)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    out = parser.parse_args().out
    v.c.dump(out, search(out.parent / "STOP"))
