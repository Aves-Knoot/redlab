"""Find the free lever schedule while two other levers change together."""

import argparse
from itertools import batched, combinations, permutations, product
from pathlib import Path
from reduce_coupled import make, POS, batch, v
from swap_search import replay
import tandem as t


def route(close):
    d = make([])
    pair = t.PAIR_CLOSE if close else t.PAIR_OPEN
    d["route"] = {
        "from": 80 if close else 0,
        "to": 123 if close else 80,
        "controls": [POS["F"]],
        "clocked": pair[-1] + 24,
        "depth": 16,
        "limit": 470,
        "fixed": [(tick, POS[key]) for tick in pair for key in "HK"],
    }
    return d


def cycle(program, wait=18, order="HKF", *, single="F", layout=None):
    d = make([]) if layout is None else layout
    steps = []
    durations = []
    checks = []
    for front, pair in (program[:2], program[2:]):
        ticks = sorted({1, *front, *pair})
        active = {"K"}
        for i, tick in enumerate(ticks):
            step = []
            for key in order:
                if tick in (front if key == single else pair):
                    step.append([POS[key], "-" if key in active else "+"])
                    active.symmetric_difference_update({key})
            remaining = ticks[i + 1] - tick if i + 1 < len(ticks) else wait
            v.require(remaining > 0, "empty interval")
            while remaining > 0:
                steps.append(step)
                durations.append(min(remaining, 40))
                remaining -= 40
                step = []
        v.require(active == {"K"}, "drift")
        checks.append(len(steps))
    states = [[] for _ in range(len(steps) + 1)]
    states[0] = states[-1] = d["states"][0]
    states[checks[0]] = d["states"][80]
    d.update(steps=steps, durations=durations, checkpoints=checks, states=states)
    return d


def shifts(front, pair):
    overlap = [i for i, n in enumerate(front) if n in pair]
    options = [
        [k for k in range(max(1, front[i] - 4), front[i] + 5) if k not in pair]
        for i in overlap
    ]
    for values in product(*options):
        new = front[:]
        for i, value in zip(overlap, values, strict=True):
            new[i] = value
        if len(set(new)) == len(front):
            yield sorted(new)


def cuts(program):
    for i, seq in enumerate(program):
        for a, b in combinations(seq, 2):
            variant = program[:]
            variant[i] = [n for n in seq if n not in (a, b)]
            yield variant


def queued(wait):
    # The apparent match at tick 28 disappears on tick 29.
    ticks = [1, 4, 6, 8, 12, 15, 18, 21, 23, 25]
    d = replay(ticks, t.q.LOW_CLOSE, wait)
    g = d["states"][len(ticks)]
    d["states"][len(ticks)] = [e for e in g if e[:2] != [2, 2]] + [
        [2, 4, "minecraft:stone"]
    ]
    d.update(cycles=1, checkpoints=[len(ticks)])
    return d


def transient():
    d = queued(4)
    ticks = [1, 4, 6, 8, 12, 15, 18, 21, 23, 25]
    d["route"] = {
        "from": 0,
        "to": len(ticks),
        "controls": [POS["F"]],
        "depth": 1,
        "limit": 64,
        "clocked": 28,
        "fixed": [(n, POS["K"]) for n in ticks],
    }
    return d


def run(root):
    root.mkdir(parents=True)

    def evaluate(jobs):
        for part in batched(jobs, 20):
            if (root / "STOP").exists():
                raise SystemExit("STOP")
            yield from batch(part)

    a, b = list(evaluate([route(False), route(True)]))
    v.require(a["status"] == b["status"] == "reached", "no front program")
    candidate = [a["clicks"], t.PAIR_OPEN, b["clicks"], t.PAIR_CLOSE]

    def orders(program):
        keys = ["".join(s) for s in permutations("HKF")]
        return {
            k: r["status"]
            for k, r in zip(
                keys, evaluate(cycle(program, order=k) for k in keys), strict=True
            )
        }

    raw = orders(candidate)
    edits = []
    for i in (0, 2):
        variants = []
        for seq in shifts(candidate[i], candidate[i + 1]):
            d = candidate[:]
            d[i] = seq
            variants.append(d)
        successes = [
            d
            for d, r in zip(variants, evaluate(map(cycle, variants)), strict=True)
            if r.get("checked") == 6
        ]
        v.require(successes, "no collision-free timing")
        candidate = successes[0]
        edits.append(
            dict(tried=len(variants), passes=len(successes), chosen=candidate[i])
        )
    v.require(candidate == t.PROGRAM, "timing changed")
    omissions = list(evaluate(map(cycle, cuts(candidate))))
    report = dict(
        opening=a,
        closing=b,
        initial_orders=raw,
        adjustments=edits,
        orders=orders(candidate),
        cuts=len(omissions),
        successful_cuts=sum(r.get("checked") == 6 for r in omissions),
        transient=list(evaluate([queued(4), queued(5), transient()])),
    )
    v.c.dump(root / "tandem_search.json", report)
    print(report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    run(p.parse_args().out)
