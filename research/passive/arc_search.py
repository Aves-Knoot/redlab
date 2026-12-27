"""Test the 54-cell floor with a double extender above the opening."""

import argparse
from itertools import batched, combinations, product
from collections import Counter
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import verify as v
import arc
import perimeter as p
from probe import batch


def request(extra, overrides=None):
    f, frames = arc.case(v.lever, "pair", extra=extra, cycles=1)

    def cells(g):
        return sorted(
            [x, y, b]
            for (x, y, z), b in (g | (overrides or {})).items()
            if "lever[" not in b
        )

    steps = [[] for _ in range(f["ticks"])]
    active = set()
    for e in f["stimuli"]:
        k = tuple(e["pos"][:2])
        steps[e["tick"] - 1].append([k, "-" if k in active else "+"])
        active.symmetric_difference_update({k})
    closed = cells(frames[-1][2])
    states = [closed] + [[] for _ in steps]
    for t, _, g in frames:
        states[t] = cells(g)
    return dict(
        bounds=[6, 9],
        ports=[(pt[:2], (pt[0], pt[1] + 1), False) for pt in [arc.F, arc.H]],
        levers={"0,7": "ceiling", "5,6": "ceiling"},
        delay=8,
        pulse=1,
        cycles=3,
        states=states,
        steps=steps,
        checkpoints=[t for t, _, _ in frames],
        durations=[1] * len(steps),
    )


def wiring(key):
    up = p.observer("up")
    east = p.observer("east")
    blocks = (up, p.DROPPER, p.LAMP, p.NOTE, p.STONE)
    a, b, c, d, e = key
    return {
        (5, 2, 0): blocks[a],
        (5, 1, 0): blocks[b],
        (5, 0, 0): blocks[c],
        (4, 0, 0): (east, up)[d],
        (2, 0, 0): blocks[e],
    }


def evaluate(args):
    mode, group = args
    jobs = [
        request(key) if mode == "extra" else request((), wiring(key)) for key in group
    ]
    return batch(jobs)


def sweep(out, workers):
    uses, ends = arc.program(())
    free = [t for t in range(1, 53) if t not in {i for i, _ in uses}]
    result = {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for mode, keys in [
            ("blocks", product(range(5), range(5), range(5), range(2), range(1, 5))),
            ("extra", combinations(free, 2)),
        ]:
            counts = Counter()
            matched = []
            for window in batched(batched(keys, 24), workers):
                v.require(not (out.parent / "STOP").exists(), "stopped")
                for group, rows in zip(
                    window, pool.map(evaluate, [(mode, g) for g in window]), strict=True
                ):
                    for key, r in zip(group, rows, strict=True):
                        status = r["status"]
                        if status == "matched":
                            v.require(r["checked"] == 6, "partial result")
                            matched.append(key)
                        elif status == "mismatch":
                            status += f" at {r['stage']}"
                        else:
                            v.require(
                                r.get("reason") == "motion outside bounds", str(r)
                            )
                            status = r["reason"]
                        counts[status] += 1
            result[mode] = dict(counts=dict(counts), matches=matched)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=3)
    args = parser.parse_args()
    v.c.dump(args.out, sweep(args.out, args.workers))
