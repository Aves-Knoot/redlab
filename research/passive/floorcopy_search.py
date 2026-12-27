"""Shift the side and roof schedule, then copy the entire floor pulse train."""

import argparse
from pathlib import Path
from itertools import batched, product
import verify as v
from crossfeed import OPEN, CLOSE, T, A, F, X, delayed
from crossfeed_search import batch, trial


def distinct(program):
    times = [t for ts in program.values() for t in ts]
    return len(set(times)) == len(times)


def options():
    # Candidate lag and second X tick before shifting the ceiling and side.
    for lag, x2 in [(12, 27), (13, 26), (14, 25), (16, 25), (21, 20)]:
        shift = lag - 7
        third = 80 + shift - lag
        for fourth in range(third + 1, third + 28):
            for fifth in range(fourth + 1, min(fourth + 13, third + 35)):
                x = [1, x2 + shift, third, fourth, fifth]
                pg = {
                    X: x,
                    A: [t + lag for t in x],
                    T: [2 + shift],
                    F: [t + shift for t in OPEN[F]],
                }
                if distinct(pg):
                    yield ("opening", lag, fourth, fifth), trial(1, pg, extra=24)
    opening, closing = delayed()
    for reverse, start in product((False, True), range(1, 52)):
        a, b = (X, A) if reverse else (A, X)
        pg = CLOSE | {a: [start], b: [start + 12]}
        if distinct(pg):
            yield ("closing", reverse, start), trial(1, opening, pg, 24)
    for wide, extra in product((0, 1), (0, 24, 48)):
        yield ("cycle", wide, extra), trial(wide, opening, closing, extra)
    for wide, source, lag in product((0, 1), (A, X), range(-12, 25)):
        ts = [t + lag for t in opening[source]]
        pg = opening | {T: ts}
        if min(ts) > 0 and distinct(pg):
            yield ("roof", wide, source[0], lag), trial(wide, pg, closing, 24)


def run(root):
    root.mkdir(parents=True)
    report = {}
    for group in batched(options(), 24):
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        results = batch([d for _, d in group])
        for ((kind, *key), d), r in zip(group, results, strict=True):
            status = r["status"]
            if r.get("reason") == "motion outside bounds":
                status = "escaped"
            v.require(status in ("matched", "mismatch", "escaped"), str(r))
            if status == "matched":
                v.require(r.get("checked") == 6, "missing check")
            report.setdefault(kind, {}).setdefault(status, []).append(key)
    v.c.dump(root / "report.json", report)
    for kind, rows in report.items():
        print(kind, {k: len(v) for k, v in rows.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    run(parser.parse_args().root)
