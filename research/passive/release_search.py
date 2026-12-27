"""Vary release-only pulses in the fully wired 24-wide mechanism."""

import argparse
from collections import Counter
from itertools import batched, product
from pathlib import Path

import verify as v
import release as m
from branch_search import batch


def jobs():
    fixture, frames = next(v.cases("release24"))
    for key in product(
        range(10, 13), range(10, 13), range(11, 14), range(16, 19), range(9, 12)
    ):
        at, aw, ft, fl, flen = key
        opened, closed = m.grids(
            v.build, v.lever, m.p.STONE, True, at=at, aw=aw, ft=ft, fl=fl, flen=flen
        )
        f = fixture | dict(blocks=sorted([*q, s] for q, s in opened.items()))
        yield key, (f, [(t, k, closed if k == 20 else opened) for t, k, _ in frames])


def shared_jobs(omit_short=False):
    import shared

    fixture, frames = next(v.cases("shared"))
    first = (None,) if omit_short else range(1, 5)
    for delays in product(first, range(1, 5), range(1, 5), range(1, 5)):
        opened, closed = shared.grids(v.build, v.lever, m.p.STONE, delays)
        f = fixture | dict(blocks=sorted([*q, s] for q, s in opened.items()))
        yield delays, (f, [(t, k, closed if k == 20 else opened) for t, k, _ in frames])


def thin_jobs():
    import thin

    f, frames = next(v.cases("thin"))
    for delays in product(range(1, 5), range(1, 5), range(9, 13), range(3, 6)):
        floor, upper, delay, mid = delays
        opened, closed = thin.grids(
            v.build, v.lever, m.p.STONE, floor=floor, upper=upper, delay=delay, mid=mid
        )
        fixture = f | dict(blocks=sorted([*k, b] for k, b in opened.items()))
        yield (
            delays,
            (fixture, [(t, k, closed if k == 20 else opened) for t, k, _ in frames]),
        )


def search(stop, source=jobs):
    matched = []
    failures = Counter()
    for group in batched(source(), 12):
        v.require(not stop.exists(), "stopped")
        for (key, _), r in zip(group, batch([d for _, d in group]), strict=True):
            if r["status"] == "matched":
                v.require(r["checked"] == 6, "incomplete replay")
                matched.append(key)
            else:
                v.require(r["status"] in ("escaped", "mismatch", "lost"), str(r))
                failures[f"{r['status']} at {r['tick']}"] += 1
    return dict(
        trials=len(matched) + sum(failures.values()), matched=matched, failures=failures
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    layout = parser.add_mutually_exclusive_group()
    layout.add_argument("--thin", action="store_true")
    layout.add_argument("--shared", action="store_true")
    layout.add_argument("--omit-short", action="store_true")
    args = parser.parse_args()
    source = shared_jobs if args.shared else jobs
    if args.thin:
        source = thin_jobs
    if args.omit_short:
        from functools import partial

        source = partial(shared_jobs, True)
    v.c.dump(args.out, search(args.out.parent / "STOP", source))
