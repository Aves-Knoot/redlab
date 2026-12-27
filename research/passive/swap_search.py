"""Search both directions together, then replay without restarting the simulator."""

import argparse
from itertools import accumulate, batched, combinations, product
from collections import Counter
from pathlib import Path
import verify as v
from coupled_search import batch, clocked, lower
from swap import q, SAME, RETIME

K = [4, 0]
BASE = lower()


def query(width, depth):
    d = clocked(False, depth)
    d["route"].update(swap=True, limit=width, clocked=60)
    return d


def intervals(ticks):
    return [b - a for a, b in zip(ticks, ticks[1:])]


def replay(a, b, wait=40):
    closed, opened = BASE["states"][0], BASE["states"][17]

    def use(t):
        v.require(
            t[0] == 1 and len(t) % 2 == 0 and min(intervals(t)) >= 1, "pulse sequence"
        )
        return [[[K, "-" if i % 2 == 0 else "+"]] for i in range(len(t))]

    return dict(
        BASE,
        steps=use(a) + use(b),
        durations=intervals(a) + [wait] + intervals(b) + [wait],
        states=[closed]
        + [[]] * (len(a) - 1)
        + [opened]
        + [[]] * (len(b) - 1)
        + [closed],
        checkpoints=[len(a), len(a) + len(b)],
        cycles=3,
    )


def cuts(seq):
    for i, j in combinations(range(len(seq)), 2):
        out = [e for k, e in enumerate(seq) if k not in (i, j)]
        if out:
            yield [t - out[0] + 1 for t in out]


def shorter(seq):
    for i, n in enumerate(intervals(seq)):
        for x in reversed(range(1, n)):
            yield [t - x if k > i else t for k, t in enumerate(seq)]


def retimes(n):
    a = intervals(q.LOW_OPEN)
    for ks in combinations(range(len(a)), n):
        for ts in product(range(1, 9), repeat=n):
            if any(a[k] == t for k, t in zip(ks, ts)):
                continue
            b = a[:]
            for k, t in zip(ks, ts):
                b[k] = t
            yield list(accumulate([1] + b))


def run(root):
    root.mkdir(parents=True)

    def stop():
        if (root / "STOP").exists():
            raise SystemExit("STOP")

    results = []
    for width, depth in [(350, 26), (1100, 30)]:
        stop()
        result = batch([query(width, depth)])[0]
        results.append(dict(width=width, depth=depth, result=result))
        print(width, depth, result, flush=True)
    v.require(result["status"] == "reached", "paired search missed")
    seq = [n for n, index in result["clicks"] if index == 1]
    v.require(
        len(seq) == len(result["clicks"])
        and batch([replay(seq, seq)])[0]["checked"] == 6,
        "continuous replay",
    )
    rounds = []

    def screen(variants, constant):
        counts = Counter()
        wins = []
        for part in batched(variants, 32):
            stop()
            trials = [replay(s if constant else q.LOW_OPEN, s) for s in part]
            for s, r in zip(part, batch(trials), strict=True):
                counts[r.get("reason", r["status"])] += 1
                if r["status"] == "matched" and r["checked"] == 6:
                    wins.append(s)
        return dict(counts=dict(counts), wins=wins)

    for fn in (cuts, shorter, cuts):
        while True:
            res = screen(fn(seq), True)
            rounds.append(dict(kind=fn.__name__, start=seq, **res))
            if not res["wins"]:
                break
            seq = min(res["wins"], key=lambda g: g[-1])
    v.require(seq == SAME, "reduced program changed")
    alt = [screen(retimes(n), False) for n in (1, 2)]
    v.require(RETIME in alt[1]["wins"], "alternative lost")
    v.c.dump(
        root / "swap_search.json", dict(results=results, rounds=rounds, alternate=alt)
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    run(p.parse_args().out)
