"""Look for removable top inputs and the extra pair needed by the narrow mechanism."""

import argparse
from itertools import batched, combinations, product
from pathlib import Path

import verify as v
import crown as m
from ceiling_search import program
from valve_search import plan, batch


def trial(narrow, opening, closing=m.CLOSE):
    dx = int(narrow)

    def shift(q):
        return (q[0] - dx, q[1])

    pads = {shift(q): (shift(s), face) for q, (s, face) in m.PADS.items()}
    closed, opened = (m.narrow if narrow else m.grids)(v.build, v.lever)
    phases = [
        (program([(t, shift(q)) for t, q in seq]), span)
        for seq, span in ((closing, 40), (opening, 72))
    ]
    return plan(opened, closed, phases, pads, [8 - dx, 9])


def jobs():
    for narrow, opening in [(False, m.OPEN), (True, m.NARROW_OPEN)]:
        yield "control", [int(narrow)], trial(narrow, opening)
        for edge, events in enumerate((opening, m.CLOSE)):
            for a, b in combinations(events, 2):
                if a[1] != b[1]:
                    continue
                pair = [opening, m.CLOSE]
                pair[edge] = [e for e in events if e not in (a, b)]
                yield (
                    "remove",
                    [int(narrow), edge, *a[1], a[0], b[0]],
                    trial(narrow, *pair),
                )
    for t in range(16, 25):
        events = [(t if when == 20 else when, q) for when, q in m.OPEN]
        if len(dict(events)) == len(events):
            yield "lower", [t], trial(False, events)
    for a, b in combinations([t for t in range(16, 36) if t not in dict(m.OPEN)], 2):
        events = sorted(m.OPEN + [(a, m.F), (b, m.F)])
        yield "add", [a, b], trial(True, events)
    for t, gap in product(range(13, 24), range(4, 17)):
        events = [(u, m.A) for u in (1, 20, 36)] + [
            (u, m.F) for u in (2, t, t + 4, t + 4 + gap, 46)
        ]
        if len(dict(events)) == len(events):
            yield "double", [t, gap], trial(True, sorted(events))


def search(stop):
    report = {}
    for group in batched(jobs(), 32):
        v.require(not stop.exists(), "stopped")
        for (kind, key, _), r in zip(
            group, batch([d for _, _, d in group]), strict=True
        ):
            row = report.setdefault(
                kind, dict(trials=0, matched=[], mismatch=0, escaped=[])
            )
            row["trials"] += 1
            if r["status"] == "matched":
                v.require(r["checked"] == 6, "incomplete")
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
