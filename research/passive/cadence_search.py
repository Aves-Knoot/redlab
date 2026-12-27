"""Find lower programs with restricted timing and compare the direct input."""

import argparse
from collections import Counter
from copy import deepcopy
from itertools import batched, product
from pathlib import Path

from swap_search import query, clocked, replay, batch, v
import cadence as c


def drive(job, direct=False):
    d = deepcopy(job)
    for grid in d["states"]:
        if not grid:
            continue
        grid[:] = [p for p in grid if p[:2] not in ([5, 1], [4, 0], [5, 0], [6, 0])]
        grid.extend([[4, 0, c.NOTE], [5, 0, c.STONE], [6, 0, c.STONE]])
        if not direct:
            grid.append([5, 1, c.RELAY])
    d["bounds"] = [7, 9]
    del d["levers"]["4,0"]
    v.require(d["ports"][-1][0] == [4, 0], "lower port")
    p = [5, 1] if direct else [6, 1]
    d["levers"][f"{p[0]},1"] = "east" if direct else "floor"
    d["ports"][-1] = [p, [4, 1] if direct else [6, 0], True]
    if "route" in d:
        d["route"]["controls"] = [p]
    else:
        d["steps"] = [[[p, op] for _, op in step] for step in d["steps"]]
    return d


def route(mode, gaps):
    if mode in ("open", "close"):
        d = drive(clocked(mode == "close", 14))
        horizon = 55
    else:
        d = drive(query(1900, 34))
        horizon = 92
    d["route"].update(gaps=gaps, clocked=horizon)
    return d


def regular():
    for count, off, on in product(range(1, 11), range(1, 9), range(1, 9)):
        yield [1 + (off + on) * (i // 2) + off * (i % 2) for i in range(2 * count)]


def run(root):
    root.mkdir(parents=True)

    def check():
        if (root / "STOP").exists():
            raise SystemExit("STOP")

    report = dict(search={}, continuous={}, direct={}, regular={})
    for mode, gaps, expected in [
        ("open", [2, 4, 6, 8], c.OPEN),
        ("close", [2, 4, 6, 8], c.CLOSE),
        ("shared", [2, 4, 6], c.SHARED),
        ("binary", [2, 4], c.BINARY),
    ]:
        check()
        r = batch([route(mode, gaps)])[0]
        print(mode, r, flush=True)
        v.require(r["status"] == "reached", "missing timing")
        path = r["clicks"]
        if mode in ("shared", "binary"):
            v.require(all(i == 1 for _, i in path), "wrong control")
            path = [t for t, _ in path]
        v.require(path == expected, "path changed")
        report["search"][mode] = dict(gaps=gaps, result=r)
    for key, (a, b) in c.PROGRAMS.items():
        check()
        waits = [15, 20, 25, 40]
        results = batch([drive(replay(a, b, w)) for w in waits])
        v.require(all(r.get("checked") == 6 for r in results), "continuous replay")
        report["continuous"][key] = dict(zip(map(str, waits), results, strict=True))
        r = batch([drive(replay(a, b), True)])[0]
        v.require(
            r["status"] == "mismatch" and r["stage"] == len(a), "direct comparison"
        )
        report["direct"][key] = r
    for source in ("original", "repeater"):
        counts = Counter()
        hits = []
        for seqs in batched(regular(), 24):
            check()
            jobs = [replay(s, s) for s in seqs]
            if source == "repeater":
                jobs = [drive(d) for d in jobs]
            for seq, r in zip(seqs, batch(jobs), strict=True):
                result = r.get("reason", r["status"])
                if result == "mismatch":
                    result = "opening" if r["stage"] == len(seq) else "reset"
                elif result == "matched":
                    hits.append(seq)
                counts[result] += 1
        report["regular"][source] = dict(counts=dict(counts), hits=hits)
    v.c.dump(root / "cadence_search.json", report)
    print(report["regular"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    run(p.parse_args().out)
