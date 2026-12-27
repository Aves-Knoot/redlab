"""Recheck ceiling timing windows and removal of any one pair of toggles."""

import argparse
from collections import defaultdict
from itertools import batched, combinations
from pathlib import Path
import verify as v
import canopy
import roofline
from valve_search import batch, plan


def program(events):
    out = defaultdict(list)
    for tick, q in events:
        out[q].append(tick)
    return dict(out)


def run_case(module, wide=True, opening=None, closing=None):
    args = (wide,) if module is canopy else ()
    return plan(
        *module.grids(v.build, v.lever, *args),
        [
            (program(module.OPEN if opening is None else opening), 96),
            (
                program(module.CLOSE if closing is None else closing),
                24 if module is canopy else 16,
            ),
        ],
        module.PADS,
        [7, 9],
    )


def variants(module, wide):
    def candidate(*pair):
        return run_case(module, wide, *pair)

    baseline = [module.OPEN, module.CLOSE]
    yield "control", [], candidate(*baseline)
    for i, events in enumerate(baseline):
        for q, times in program(events).items():
            for a, b in combinations(times, 2):
                pair = baseline.copy()
                pair[i] = [e for e in events if e not in ((a, q), (b, q))]
                yield "remove", [i, *q, a, b], candidate(*pair)
    for edge, old, choices in (
        [(0, 70, range(50, 96)), (1, 9, range(1, 17))]
        if module is roofline
        else [(0, 55, range(50, 73)), (1, 9, range(1, 23))]
    ):
        events = baseline[edge]
        for t in choices:
            length = 2 if module is canopy and edge == 0 else 1
            moved = [
                (u + t - old if old <= u < old + length else u, q) for u, q in events
            ]
            if len(dict(moved)) != len(events):
                continue
            pair = baseline.copy()
            pair[edge] = sorted(moved)
            yield ("open" if edge == 0 else "close"), [t], candidate(*pair)


def search(stop):
    result = {}
    for name, module, wide in [
        ("roofline", roofline, True),
        ("canopy", canopy, True),
        ("canopy_side", canopy, False),
    ]:
        report = {}
        for group in batched(variants(module, wide), 24):
            v.require(not stop.exists(), "stopped")
            for (kind, key, _), row in zip(
                group, batch([d for _, _, d in group]), strict=True
            ):
                v.require(row["status"] in ("matched", "mismatch"), str(row))
                stats = report.setdefault(kind, dict(tried=0, passed=[]))
                stats["tried"] += 1
                if row["status"] == "matched":
                    v.require(row["checked"] == 6, "partial")
                    stats["passed"].append(key)
        result[name] = report
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    v.c.dump(args.out, search(args.out.parent / "STOP"))
