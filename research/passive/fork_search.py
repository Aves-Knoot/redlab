"""Measure the cost of restoring the rear pistons in the one-input rig."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import batched, product
from pathlib import Path
import argparse

from settled import (
    E,
    W,
    U,
    D,
    WOOL,
    STONE,
    NOTE,
    LAMP,
    SENSE,
    REPEAT,
    q,
    batch,
    metric,
    v,
)
import bridge
from forked import BULB, LOWER, UPPER

DROP = "dropper[facing=east,triggered=false]"
WATCHED = (NOTE, LAMP, DROP, BULB)
PROBES = (E, W, U, D, WOOL, STONE, NOTE, BULB, LAMP, DROP, *SENSE)
STORAGE = {(4, 2): "sticky_piston[extended=false,facing=west]", (3, 2): None}


def variants():
    for b, material, west, east, support in product(
        SENSE,
        WATCHED,
        REPEAT,
        REPEAT,
        ("sticky_piston[extended=false,facing=east]", "obsidian"),
    ):
        yield (
            "upper",
            b,
            LOWER
            | UPPER
            | {(2, 8): material, (3, 8): west, (4, 8): east, (0, 6): support},
        )
    for b, s in product(SENSE, (*WATCHED, STONE, WOOL)):
        yield "lower", b, LOWER | {(2, 0): s}
    for b, k, r, s, f in product(
        SENSE,
        (E, WOOL, STONE, U, W, D, NOTE, BULB),
        PROBES,
        (E, D, W, U, WOOL, STONE, q.DUST, NOTE, BULB, *SENSE),
        (E, WOOL),
    ):
        yield "restored", b, STORAGE | {(4, 0): k, (3, 0): r, (3, 1): s, (4, 1): f}


def test(b, edits, reset=False):
    d = bridge.trial((b, D, WOOL, REPEAT[0]), reset)
    # The retracted storage head leaves (3,2) open in the closed setup only.
    # A successful opening still requires a stone in that frame position.
    for index in (0, 3):
        g = d["states"][index]
        changes = {p: s for p, s in edits.items() if index == 0 or p != (3, 2)}
        g[:] = [e for e in g if tuple(e[:2]) not in changes]
        g.extend([x, y, "minecraft:" + s] for (x, y), s in changes.items() if s)
        g.sort()
    return d


def record(b, edits, opening, result):
    return dict(
        sensor=b,
        edits=sorted([x, y, s] for (x, y), s in edits.items()),
        opening=opening,
        outcome=result,
    )


def run(root, workers):
    root.mkdir(parents=True)
    rows = {
        key: dict(
            counts=Counter(),
            quiet=Counter(),
            returns=Counter(),
            errors=Counter(),
            wins=[],
            first_miss=None,
        )
        for key in ("upper", "lower", "restored")
    }
    limits = dict(upper=7, lower=5, restored=5)
    with ThreadPoolExecutor(max_workers=workers) as pool:

        def evaluate(jobs):
            return [r for part in pool.map(batch, batched(jobs, 24)) for r in part]

        for chunk in batched(variants(), 96):
            if (root / "STOP").exists():
                raise SystemExit("STOP")
            follow = []
            for (key, b, edits), result in zip(
                chunk, evaluate([test(b, e) for _, b, e in chunk]), strict=True
            ):
                row = rows[key]
                tag, m = metric(result)
                row["counts"][tag] += 1
                if tag == "error":
                    row["errors"][result["reason"]] += 1
                if tag == "quiet":
                    row["quiet"][str(len(m[0]))] += 1
                if tag == "opened" or (tag == "quiet" and len(m[0]) >= limits[key]):
                    follow.append((row, b, edits, m))
            for (row, b, edits, m), r in zip(
                follow,
                evaluate([test(b, e, True) for _, b, e, _ in follow]),
                strict=True,
            ):
                row["returns"][r.get("reason", r["status"])] += 1
                if r["status"] == "matched":
                    row["wins"].append(record(b, edits, m, r))
                elif row["first_miss"] is None:
                    row["first_miss"] = record(b, edits, m, r)
    v.c.dump(root / "fork_search.json", rows)
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--workers", type=int, default=2)
    args = p.parse_args()
    for key, row in run(args.out, args.workers).items():
        print(key, row["counts"], row["quiet"], row["returns"])
