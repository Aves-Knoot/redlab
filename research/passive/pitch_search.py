"""Screen the two observer paths, shielding and sensor types in a 6 by 9 plane."""

import argparse
from collections import Counter
from itertools import batched, product
from pathlib import Path

import verify as v
import pitch as p
from probe import batch

# Sensor, wool under the top line, top receiver, former storage piston,
# right bank receiver, and the two lower wool options.
SPACE = ((p.SCULK, p.TUNED), range(4), range(4), range(4), (v.STONE, p.WOOL), range(4))


def trial(config, opening=None, closing=None, cycles=1, hold=142):
    sensor, shield, roof, side, receiver, low = config

    def blocks(closed):
        g = p.grid(v.lever, sensor, closed)
        del g[p.K]
        for x in (3, 4):
            g[x, 7, 0] = p.WOOL if shield & (1 << (x - 3)) else p.GLASS
        g[3, 8, 0] = (p.LINE, v.STONE, p.WOOL, p.rim.observer("east"))[roof]
        g[4, 6, 0] = (p.WOOL, v.STONE, p.GLASS, p.rim.piston("west"))[side]
        g[5, 6, 0] = receiver
        if low & 1:
            g[4, 1, 0] = p.WOOL
        if low & 2:
            g[5, 2, 0] = p.WOOL
            g[5, 0, 0] = g[5, 1, 0]
            g[5, 1, 0] = p.rim.observer("down")
        return sorted([x, y, b] for (x, y, z), b in g.items())

    initial = blocks(True)
    steps, states, durations, checks = [], [initial], [], []
    for times, goal in (
        (opening or p.q.LOW_OPEN, blocks(False)),
        (closing or p.q.LOW_CLOSE, initial),
    ):
        v.require(
            times[0] == 1 and len(times) % 2 == 0 and times[-1] <= hold,
            "lever sequence",
        )
        for i, t in enumerate(times):
            n = (times[i + 1] if i + 1 < len(times) else hold + 1) - t
            v.require(n > 0, "click order")
            step = [[p.K[:2], "+" if i % 2 else "-"]]
            while n:
                steps.append(step)
                states.append([])
                durations.append(min(n, 40))
                step = []
                n -= durations[-1]
        states[-1] = goal
        checks.append(len(steps))
    return dict(
        bounds=[6, 9],
        delay=8,
        pulse=1,
        cycles=cycles,
        ports=[[p.K[:2], (4, 1), True]],
        levers={"4,0": "ceiling"},
        steps=steps,
        states=states,
        durations=durations,
        checkpoints=checks,
    )


def classify(d, r):
    if r["status"] == "matched":
        v.require(r["checked"] == 2 * d["cycles"], "short replay")
        return "matched"
    if r["status"] == "error":
        return r["reason"]
    v.require(r["status"] == "mismatch", "unexpected result")
    if not r["stage"]:
        return "setup"
    return "opening" if r["stage"] == d["checkpoints"][0] else "reset"


def run(root):
    root.mkdir(parents=True)
    phases = Counter()
    hits = []
    repeat = Counter()
    for group in batched(product(*SPACE), 24):
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        jobs = [trial(k) for k in group]
        for k, d, r in zip(group, jobs, batch(jobs), strict=True):
            phase = classify(d, r)
            phases[phase] += 1
            if phase == "matched":
                hits.append(k)
    jobs = [trial(k, cycles=3, hold=120) for k in hits]
    for d, r in zip(jobs, batch(jobs), strict=True):
        repeat[classify(d, r)] += 1
    report = dict(first=dict(phases), hits=hits, repeated=dict(repeat))
    v.c.dump(root / "report.json", report)
    print(phases, repeat)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    run(parser.parse_args().root)
