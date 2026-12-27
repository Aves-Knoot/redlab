"""Reproduce both lower signal replacements and run the clocked search."""

from collections import Counter
from itertools import batched, product
from pathlib import Path
import argparse
import verify as v
from verify import coupled as q, edge
from probe import batch
import prune


def alter(d, name, changes):
    x, y = q.h.CONTROLS[name][:2]
    del d["levers"][f"{x},{y}"]
    d["ports"] = [p for p in d["ports"] if p[0] != [x, y]]
    d["steps"] = [[pair for pair in s if pair[0] != [x, y]] for s in d["steps"]]
    for grid in d["states"]:
        if not grid:
            continue
        for (a, b), block in changes.items():
            grid[:] = [p for p in grid if p[:2] != [a, b]]
            grid.append([a, b, "minecraft:" + block])
    return d


def sense(sensor, phase, duration):
    d = prune.program()
    for i in (24, 7):
        for key in ("states", "steps", "durations"):
            del d[key][i]
    d["checkpoints"] = [17, 30]
    d["durations"][phase] = duration
    return alter(d, "L", dict(q.BASE) | {(5, 1): edge.SENSORS[sensor]})


def lower():
    d = alter(sense(1, 11, 3), "Z", q.LOWER)

    # Keep the upper assembly closed while exercising the bottom stack.
    def fixed(x, y, b):
        return y >= 5 or (y == 4 and x in (1, 3, 4))

    d["states"][17] = sorted(
        [p for p in d["states"][17] if not fixed(*p)]
        + [p for p in d["states"][0] if fixed(*p)]
    )
    d["steps"] = [[] for _ in d["steps"]]
    return d


def clocked(closing, clicks):
    return dict(
        lower(),
        route={
            "from": 17 if closing else 0,
            "to": 30 if closing else 17,
            "controls": [[4, 0]],
            "limit": 900 if closing else 950,
            "depth": clicks,
            "clocked": 45 if closing else 48,
        },
    )


def run(root):
    root.mkdir(parents=True)

    def check():
        if (root / "STOP").exists():
            raise SystemExit("STOP")

    outcomes = Counter()
    winners = []
    failures = {}
    configs = product(range(len(edge.SENSORS)), range(10, 16), range(1, 9))
    for chunk in batched(configs, 24):
        check()
        results = batch([sense(*params) for params in chunk])
        for params, r in zip(chunk, results, strict=True):
            k = r["status"]
            if k == "matched":
                winners.append(params)
            else:
                if k == "mismatch":
                    k += f"_{r['stage']}"
                failures.setdefault(k, dict(params=params, result=r))
            outcomes[k] += 1
    report = dict(
        sweep=dict(counts=dict(outcomes), passes=winners, first_failures=failures),
        search={},
    )
    for direction, cap in [("close", 16), ("open", 6), ("open", 8), ("open", 10)]:
        check()
        (result,) = batch([clocked(direction == "close", cap)])
        report["search"][f"{direction}_{cap}"] = result
    v.c.dump(root / "report.json", report)
    v.require(
        report["search"]["close_16"]["clicks"] == q.LOW_CLOSE
        and report["search"]["open_10"]["clicks"] == q.LOW_OPEN,
        "route drift",
    )
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    run(p.parse_args().out)
