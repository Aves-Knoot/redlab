"""Can a lever at (6,4) do both jobs of the overlapping directional outputs?"""

import argparse
import json
from collections import Counter
from copy import deepcopy
from itertools import product, batched
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "drives"))
from probe import batch

SOURCE = json.loads((HERE.parent / "planar2/drive.json").read_bytes())
REFERENCE = (0, 2, 2, 5, False)
CHECKS = [i for i in range(1, 19) if i not in (5, 6)]
MOUNT = {"ceiling": (0, 1), "floor": (0, -1), "east": (-1, 0), "west": (1, 0)}


def trial(mask, lead, width, tail, boost):
    d = deepcopy(SOURCE)
    d["ports"] = [item for item in d["ports"] if item[0] != [7, 3]]
    steps = d["steps"]
    for step in steps:
        for op in step:
            if op[0] == [7, 3]:
                op[0] = [6, 4]
    moved = [event for i, event in enumerate(steps[0]) if mask & (1 << i)]
    steps[0] = [event for event in steps[0] if event not in moved]
    steps[7].extend(moved)
    if boost:
        steps[5].append([[6, 5], "+"])
        steps[6].append([[6, 5], "-"])
    durations = [8] * len(steps)
    durations[4:7] = [lead, width, tail]
    d.update(
        levers={"6,4": "ceiling"}, durations=durations, checkpoints=[13], bounds=[7, 7]
    )
    return d


def convert(d, site, mount):
    x, y = map(int, site.split(","))
    dx, dy = MOUNT[mount]
    support = (x + dx, y + dy)
    if not all(0 <= v < 7 for v in support):
        return None
    v = deepcopy(d)
    v["levers"][site] = mount
    used = {tuple(p[:2]) for s in d["states"] for p in s} | {
        tuple(p[0]) for p in d["ports"]
    }
    if support not in used:
        for s in v["states"]:
            s.append([*support, "minecraft:stone"])
    return v


def options(d):
    for (x, y), _, _ in d["ports"]:
        site = f"{x},{y}"
        if site in d["levers"]:
            continue
        for mount in MOUNT:
            v = convert(d, site, mount)
            if v is not None:
                yield (site, mount), v


def score(items):
    for group in batched(items, 32):
        for (key, _), r in zip(group, batch([v for _, v in group]), strict=True):
            yield key, r


def witness():
    d = trial(*REFERENCE)
    d["checkpoints"] = CHECKS
    return d


def run(out):
    out.mkdir(parents=True)
    keys = product(
        range(8), range(2, 9), (1, 2, 3, 4, 5, 8), range(1, 9), (False, True)
    )
    counts = Counter()
    hits = []
    for key, r in score((k, trial(*k)) for k in keys):
        counts[r["status"] + "_" + str(r.get("stage", "end"))] += 1
        if r["status"] == "matched":
            hits.append(key)
    if REFERENCE not in hits:
        raise ValueError("Reference stopped working")
    d = witness()
    singles = list(score(options(d)))
    feasible = {}
    for (site, mount), r in singles:
        if r["status"] == "matched":
            feasible.setdefault(site, []).append(mount)

    def combinations():
        for selection in product(*feasible.values()):
            v = d
            for site, mount in zip(feasible, selection, strict=True):
                v = convert(v, site, mount)
            yield selection, v

    combined = list(score(combinations()))
    winners = [
        v
        for (_, v), (_, r) in zip(combinations(), combined, strict=True)
        if r["status"] == "matched"
    ]
    best = min(winners, key=lambda v: len(v["states"][0]))
    forced = [p for p, _, _ in best["ports"] if f"{p[0]},{p[1]}" not in best["levers"]]
    omissions = []
    for p in forced:
        v = deepcopy(best)
        v["steps"] = [[event for event in step if event[0] != p] for step in v["steps"]]
        omissions.append((p, batch([v])[0]))
    report = dict(
        tested=sum(counts.values()),
        outcomes=counts,
        winners=hits,
        reference=REFERENCE,
        singles=singles,
        sites=list(feasible),
        combined=combined,
        forced=forced,
        omissions=omissions,
        replay=batch([best])[0],
    )
    print(counts, len(winners), best["levers"], forced, report["replay"])
    for name, obj in (("report", report), ("drive", best)):
        (out / f"{name}.json").write_text(json.dumps(obj, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
