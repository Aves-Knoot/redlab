"""Check repeating lower rhythms and alternate stopping points."""

import argparse
from collections import Counter
from itertools import accumulate, batched, cycle, islice, product
from pathlib import Path

from cadence_search import batch, c, drive, replay, v


def pattern(gaps, pairs):
    return tuple(accumulate(islice(cycle(gaps), 2 * pairs - 1), initial=1))


def patterns():
    seen = set()
    for n in range(3, 8):
        for gaps in product((2, 4, 6) if n < 6 else (2, 4), repeat=n):
            for pairs in range(n, 14):
                seq = pattern(gaps, pairs)
                if seq not in seen:
                    seen.add(seq)
                    yield gaps, seq


def run(root):
    root.mkdir(parents=True)

    def evaluate(cases):
        for part in batched(cases, 24):
            if (root / "STOP").exists():
                raise SystemExit("STOP")
            jobs = [drive(replay(a, b)) for g, a, b in part]
            yield from zip(part, batch(jobs), strict=True)

    def status(a, r):
        if r["status"] != "mismatch":
            return r.get("reason", r["status"])
        v.require(r["stage"] >= len(a), "unexpected stage")
        return f"cycle_{r['cycle']}_" + ("open" if r["stage"] == len(a) else "reset")

    counts = Counter()
    opened = []
    for (g, a, _), r in evaluate((g, a, a) for g, a in patterns()):
        key = status(a, r)
        counts[key] += 1
        if key not in ("cycle_1_open", "motion outside bounds"):
            opened.append((g, a))
    rows = []
    for g, a in opened:
        options = (
            (g, a, pattern(g[i:] + g[:i], k))
            for i in range(len(g))
            for k in range(1, 16)
        )
        stops = Counter()
        wins = []
        for (_, _, b), r in evaluate(options):
            stops[status(a, r)] += 1
            if r["status"] == "matched":
                wins.append(b)
        fallback = batch([drive(replay(a, c.CLOSE))])[0]
        rows.append(
            dict(
                gaps=g,
                opening=a,
                rotations=dict(stops),
                wins=wins,
                separate_close=fallback,
            )
        )
    report = dict(counts=dict(counts), openings=rows)
    v.c.dump(root / "cadence_period.json", report)
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
