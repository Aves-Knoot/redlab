"""Bounded searches for a passive lower observer followed by continuous replay."""

import argparse
from collections import Counter
from copy import deepcopy
from itertools import batched, product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "drives"))
from probe import batch  # noqa: E402

BASE = json.loads((HERE.parent / "planar3/drive.json").read_bytes())
BANK, PUSH, STORE, LATCH = [2, 0], [4, 0], [6, 0], [6, 4]
REFERENCE = (3, 3, 4, 3, 0)


def raised():
    """Park the center bottom stone one block higher before the handoff."""
    d = deepcopy(BASE)
    d["steps"][1].append([BANK, "+"])
    for i in (2, 3, 4):
        for p in d["states"][i]:
            if p[:2] == [3, 0]:
                p[2] = p[2].replace("false", "true")
            if p[:2] == [3, 1]:
                p[1] = 2
        d["states"][i].append(
            [3, 1, "minecraft:piston_head[facing=up,short=false,type=sticky]"]
        )
    d["steps"][4] = [[BANK, "-"]]
    return d


def splice(d, lo, hi, path):
    v = deepcopy(d)
    v["steps"][lo:hi] = [s for s, n in path]
    v["durations"][lo:hi] = [n for s, n in path]
    v["states"][lo + 1 : hi] = [[] for _ in range(len(path) - 1)]
    v["checkpoints"] = [i for i, s in enumerate(v["states"]) if i and s]
    return v


def request(d, lo, hi, controls):
    prefix = [
        op
        for step in d["steps"][lo:hi]
        for op in step
        if op[0] not in controls + [PUSH]
    ]
    r = dict(
        controls=controls,
        depth=8,
        limit=2600,
        pairs=True,
        prefix=prefix,
        short=[1, 2, 3, 4],
    )
    r.update({"from": lo, "to": hi})
    return dict(d, route=r)


def solve():
    d = raised()
    jobs = [
        request(d, lo, hi, controls)
        for lo, hi, controls in [
            (4, 7, [BANK, LATCH]),
            (8, 11, [BANK, STORE]),
            (16, 18, [BANK]),
        ]
    ]
    results = batch(jobs)
    routes = []
    for j, r in zip(jobs, results, strict=True):
        if r["status"] != "reached":
            raise ValueError(r)
        routes.append(dict(request=j["route"], result=r))
    for obj in reversed(routes[1:]):
        r = obj["request"]
        path = deepcopy(obj["result"]["path"])
        path[0][0][:0] = r["prefix"]
        d = splice(d, r["from"], r["to"], path)
    # The reference used this observer as a directly written port. It is now
    # immutable input geometry, completely unavailable to the command interface.
    d["ports"] = [q for q in d["ports"] if q[0] != PUSH]
    for g in d["states"]:
        if g:
            g.append([*PUSH, "minecraft:observer[facing=west,powered=false]"])
    if any(p == PUSH for step in d["steps"] for p, _ in step):
        raise ValueError("forced pulse")
    return d, routes


def timing(lead, duration, rise, width, order):
    a, b = (BANK, rise, "+"), (LATCH, lead, "+")
    if order:
        a, b = b, a
    actions = {}
    for p, t, c in [
        (BANK, 0, "-"),
        a,
        b,
        (LATCH, lead + duration, "-"),
        (BANK, rise + width, "-"),
    ]:
        actions.setdefault(t, []).append([p, c])
    ts = sorted(actions)
    return [(actions[t], n - t) for t, n in zip(ts, ts[1:] + [ts[-1] + 9], strict=True)]


def run(out):
    out.mkdir(parents=True)
    d, routes = solve()
    witness = splice(d, 4, 7, timing(*REFERENCE))
    raw = splice(d, 4, 7, routes[0]["result"]["path"])
    replays = batch([raw, witness])
    if any(r["status"] != "matched" for r in replays):
        raise ValueError(replays)
    counts = Counter()
    hits = []
    keys = (
        k
        for k in product(range(3, 7), range(1, 6), range(1, 7), range(1, 13), range(2))
        if k[4] == 0 or k[0] == k[2]
    )
    for chunk in batched(keys, 24):
        if (out / "STOP").exists():
            raise InterruptedError("stopped before next batch")
        cases = [splice(d, 4, 7, timing(*k)) for k in chunk]
        for k, r in zip(chunk, batch(cases), strict=True):
            if r.get("reason") == "motion outside bounds":
                counts["escaped"] += 1
                continue
            counts[r["status"]] += 1
            if r["status"] == "matched":
                hits.append(k)
            elif r["status"] != "mismatch":
                raise ValueError(r)
    if REFERENCE not in hits:
        raise ValueError("reference failed")
    report = dict(
        routes=routes, replays=replays, counts=counts, selected=REFERENCE, passing=hits
    )
    for name, data in (("routes", report), ("drive", witness)):
        (out / f"{name}.json").write_text(
            json.dumps(data, separators=(",", ":")) + "\n"
        )
    print(counts, replays)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
