"""Vary both receiver blocks in the seven-square perimeter circuit."""

import argparse
from itertools import batched, product
from pathlib import Path
import verify as v
import perimeter as p
from probe import batch

CHOICES = {
    "empty": None,
    "dropper": p.DROPPER,
    "note": p.NOTE,
    "lamp": p.LAMP,
    "bulb": p.BULB,
}


def trial(west, east, delay=32):
    def grid(closed):
        return [
            [x, y, b]
            for (x, y), b in sorted(
                p.grid(closed, CHOICES[west], CHOICES[east]).items()
            )
        ]

    closed, opened = grid(True), grid(False)
    states = [closed]
    steps = []
    durations = []
    checkpoints = []
    for edge, goal in (("-", opened), ("+", closed)):
        remaining = delay
        while remaining:
            steps.append([[p.INPUT, edge]] if remaining == delay else [])
            durations.append(min(40, remaining))
            remaining -= durations[-1]
            states.append([])
        states[-1] = goal
        checkpoints.append(len(steps))
    return dict(
        ports=[[p.INPUT, (3, 6), True]],
        levers={"3,7": "floor"},
        bounds=[7, 8],
        steps=steps,
        durations=durations,
        states=states,
        checkpoints=checkpoints,
        cycles=3,
        delay=8,
        pulse=1,
    )


def run(root):
    root.mkdir(parents=True)
    rows = []
    for group in batched(product(CHOICES, CHOICES, (32, 61)), 20):
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        results = batch([trial(*k) for k in group])
        for (west, east, delay), r in zip(group, results, strict=True):
            v.require(r["status"] in ("mismatch", "matched"), str(r))
            rows.append(
                dict(
                    west=west,
                    east=east,
                    delay=delay,
                    matched=r.get("checked") == 6,
                    failure=None
                    if r["status"] == "matched"
                    else [r["cycle"], r["stage"]],
                    differences=[pos[:2] for pos, _, _ in r.get("diff", [])],
                )
            )
    v.c.dump(root / "report.json", rows)
    print(len(rows), "trials,", sum(r["matched"] for r in rows), "perimeter matches")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    run(parser.parse_args().root)
