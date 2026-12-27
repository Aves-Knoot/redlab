"""Retiming and finite observer-output placement test for the 7x7 exchange."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/drives"))
from probe import batch, encode  # noqa: E402
from solve import (  # noqa: E402
    D,
    add,
    advance,
    bfs,
    build_extended,
    exchange_core,
    frame,
    transform,
    receivers,
)

# (Observer output cell, cell toward which it emits, initially active).
PORTS = [
    ((2, 0), (3, 0), True),
    ((0, 1), (0, 2), True),
    ((0, 5), (0, 4), True),
    ((5, 6), (4, 6), True),
    ((2, 6), (3, 6), True),
    ((4, 0), (5, 0), False),
    ((6, 0), (6, 1), False),
    ((7, 3), (6, 3), False),
    ((6, 5), (6, 4), True),
    ((6, 4), (5, 4), False),
    ((6, 6), (5, 6), False),
]
AUX = (7, 3)
# Each reference is a one-based mechanical action in the rotated mask-12 plan.
# Stage 15 includes an extra automatic rear pulse. The final two steps
# deliberately extend and retrieve the pusher across the bank's closing edge.
GROUPS = [
    [1, 2, 3, 5, 6, 7],
    *[[i] for i in range(8, 18)],
    [20, 18, 21, 4],
    [19, 22],
    [23, 24],
    [30, 25, 24],
    [26],
    [27, 28, 29, 31, 32, 16],
    [17],
]
# Source numbers below are zero-based indices into PORTS.
OUTPUTS = [
    [(0, "-"), (1, "-"), (2, "-"), (4, "-")],
    [(6, "+")],
    [(6, "-")],
    [(8, "-")],
    [(5, "!")],
    [(9, "+")],
    [(9, "-")],
    [(10, "+")],
    [(6, "!")],
    [(5, "+")],
    [(5, "-")],
    [(10, "-"), (7, "+"), (3, "-")],
    [(7, "-")],
    [(7, "!")],
    [(3, "+"), (10, "!")],
    [(8, "+")],
    [(5, "+"), (0, "+"), (1, "+"), (2, "+"), (4, "+")],
    [(5, "-")],
]
OPEN = 13


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def fixture():
    core = bfs(2, *exchange_core(), True, 36, True)
    start, plan, _, bounds, hole = transform(build_extended(core, 12, True), 1)
    states = [encode(start)]
    s = start
    swept = set(start)
    for i, group in enumerate(GROUPS, 1):
        for action in group:
            s = advance(s, plan[action - 1], bounds)
            require(s is not None, (i, action))
            swept.update(s)
        if i == OPEN:
            require(
                hole.isdisjoint(s) and all(s.get(p) == "#" for p in frame(hole)),
                "open frame",
            )
        states.append(encode(s))
    require(s == start and all(start[p] == "#" for p in hole), "reset")
    steps = [[(PORTS[j][0], op) for j, op in events] for events in OUTPUTS]
    return dict(
        states=states, ports=PORTS, steps=steps, cycles=3, delay=8, pulse=1
    ), bounds - swept


def relocate(job, old, src, target):
    return dict(
        job,
        ports=[
            (src, target, on) if q == old else (q, r, on) for q, r, on in job["ports"]
        ],
        steps=[[(src if p == old else p, op) for p, op in s] for s in job["steps"]],
    )


def screen(jobs):
    rows = []
    for i in range(0, len(jobs), 16):
        part = jobs[i : i + 16]
        result = batch(part)
        require(len(part) == len(result), "missing result")
        rows.extend(result)
    return rows


def compact(job):
    # Every merge is checked through all three full cycles. Keep both endpoints.
    history = []
    keep = list(range(len(job["states"])))
    while True:
        jobs = []
        drop = []
        for i in range(1, len(keep) - 1):
            if keep[i] == OPEN:
                continue
            steps = job["steps"]
            both = steps[i - 1] + steps[i]
            if len(set(q for q, op in both)) != len(both):
                continue
            jobs.append(
                dict(
                    job,
                    steps=steps[: i - 1] + [both] + steps[i + 1 :],
                    states=job["states"][:i] + job["states"][i + 1 :],
                )
            )
            drop.append(i)
        rows = screen(jobs)
        history.append(
            [dict(remove=keep[idx], result=row) for idx, row in zip(drop, rows)]
        )
        first = next((j for j, r in enumerate(rows) if r["status"] == "matched"), None)
        if first is None:
            return job, keep, history
        keep.pop(drop[first])
        job = jobs[first]


def placements(job, free):
    active = {p for p, _, _ in job["ports"]}
    for q in sorted(free - active):
        for d in D.values():
            r = add(q, d)
            if min(r) >= 0 and max(r) < 7:
                yield (q, r), relocate(job, AUX, q, r)


def conflict(free):
    """Consider *all* unused-in-motion cells, even those allocated elsewhere."""
    core = bfs(2, *exchange_core(), True, 36, True)
    s, plan, _, bounds, _ = transform(build_extended(core, 12, True), 1)
    choices = []
    for i, group in enumerate(GROUPS, 1):
        if i in (6, 12):
            base = (5, 3) if i == 6 else (6, 2)
            possible = []
            for q in sorted(free):
                for d in D.values():
                    r = add(q, d)
                    hit = receivers(s, q, r)
                    if base in hit:
                        possible.append(
                            dict(
                                source=q,
                                target=r,
                                mode=hit[base],
                                others=sorted(set(hit) - {base}),
                            )
                        )
            choices.append(dict(stage=i, base=base, ports=possible))
        for a in group:
            s = advance(s, plan[a - 1], bounds)
    return choices


def channels(job):
    waves = {}
    for q, r, on in job["ports"]:
        wave = "".join(
            next((op for p, op in step if p == q), ".") for step in job["steps"]
        )
        waves.setdefault((on, wave), []).append(q)
    return [
        dict(initial=on, pattern=wave, sources=ports)
        for (on, wave), ports in waves.items()
    ]


def run(out):
    job, free = fixture()
    require(screen([job])[0]["status"] == "matched", "seed probe")
    best, kept, history = compact(job)
    jobs = [
        dict(j, delay=d, pulse=p)
        for j in (job, best)
        for d in range(4, 13)
        for p in (1, 2)
    ]
    timings = [
        dict(stages=len(j["steps"]), delay=j["delay"], pulse=j["pulse"], result=r)
        for j, r in zip(jobs, screen(jobs))
    ]
    candidates = list(placements(job, free))
    rows = screen([trial for _, trial in candidates])
    substitutions = [
        dict(source=q, target=r, result=res)
        for ((q, r), _), res in zip(candidates, rows)
    ]
    silent = [
        dict(
            best,
            steps=[[(p, op) for p, op in step if p != q] for step in best["steps"]],
        )
        for q, _, _ in PORTS
    ]
    omitted = [dict(source=q, result=r) for (q, _, _), r in zip(PORTS, screen(silent))]
    report = dict(
        conflict=conflict(free),
        channels=channels(best),
        omitted=omitted,
        kept=kept,
        initial_open=OPEN,
        compact_open=kept.index(OPEN),
        timings=timings,
        merges=history,
        substitutions=substitutions,
    )
    print(kept, Counter(r["status"] for r in rows))
    out.mkdir(parents=True)
    for name, data in [("drive", job), ("compact", best), ("report", report)]:
        (out / (name + ".json")).write_text(
            json.dumps(
                data, indent=2 if name == "report" else None, separators=(",", ": ")
            )
            + "\n"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
