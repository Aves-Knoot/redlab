"""Reconstruct the successful seeded search and try deleting every same-switch pair."""

import argparse
from itertools import batched
from pathlib import Path
from reduce_coupled import make, POS, batch, v
from tandem_search import cycle, cuts
import listen as s


def layout():
    d = make([])
    del d["levers"][",".join(map(str, POS["F"]))]
    d["ports"] = [p for p in d["ports"] if tuple(p[0]) != POS["F"]]
    for i in (0, 80, 123):
        d["states"][i].append([*POS["F"], "minecraft:" + s.TUNED])
        d["states"][i].sort()
    return d


def route(close):
    d = layout()
    d["route"] = {
        "from": 80 if close else 0,
        "to": 123 if close else 80,
        "depth": 26,
        "limit": 205 if close else 480,
        "controls": [POS["H"]],
        "clocked": 145,
        "beam_seed": 1 if close else 2,
        "fixed": [
            (tick, POS["K"])
            for tick in (s.q.LOW_CLOSE if close else [n + 5 for n in s.q.LOW_OPEN])
        ],
    }
    return d


def replay(program, wait=40):
    return cycle(program, wait, "KH", single="H", layout=layout())


def rank(plan):
    return (
        len(set(plan[0]) & set(plan[1])) + len(set(plan[2]) & set(plan[3])),
        max(plan[0]) + max(plan[2]),
    )


def run(root):
    root.mkdir(parents=True)

    def evaluate(jobs):
        for part in batched(jobs, 20):
            if (root / "STOP").exists():
                raise SystemExit("STOP")
            yield from batch(part)

    a, b = [next(evaluate([route(close)])) for close in (False, True)]
    v.require(a["status"] == b["status"] == "reached", "route")
    program = [a["clicks"], [n + 5 for n in s.q.LOW_OPEN], b["clicks"], s.q.LOW_CLOSE]
    rounds = []
    v.require(batch([replay(program)])[0].get("checked") == 6, "initial replay")
    while True:
        options = list(cuts(program))
        hits = [
            candidate
            for candidate, r in zip(
                options, evaluate(map(replay, options)), strict=True
            )
            if r.get("checked") == 6
        ]
        rounds.append(dict(program=program, tested=len(options), matched=len(hits)))
        if not hits:
            break
        program = min(hits, key=rank)
    v.require(program == s.PROGRAM, "click drift")
    controls = batch([replay(program, n) for n in (40, 80)])
    v.require(all(c.get("checked") == 6 for c in controls), "settling")
    v.c.dump(
        root / "report.json",
        dict(opening=a, closing=b, rounds=rounds, controls=controls),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    run(parser.parse_args().root)
