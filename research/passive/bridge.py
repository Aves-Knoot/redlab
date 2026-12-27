"""Vary the side detector and upper delay. Keep only repeatable partial motion."""

import argparse
from collections import Counter
from itertools import product, batched
from pathlib import Path

from settled import (
    BASE,
    SCULK,
    TUNED,
    WOOL,
    D,
    U,
    STONE,
    REPEAT,
    edge,
    metric,
    batch,
    v,
)
import wool


def trial(config, returning=False):
    sensor, reader, bridge, repeater = config

    def cells(index):
        g = (
            wool.grid(sensor, bridge)
            if not index
            else {(x, y): b for x, y, b in BASE["states"][index]}
        )
        for p, b in [
            ((5, 0), sensor),
            ((5, 1), reader),
            ((5, 2), bridge),
            ((3, 8), repeater),
            ((4, 1), "redstone_block"),
        ]:
            g[p] = "minecraft:" + b
        return sorted([x, y, b] for (x, y), b in g.items())

    closed = cells(0)
    p = [5, 6]
    return dict(
        BASE,
        ports=[[p, [5, 7], True]],
        levers={"5,6": "ceiling"},
        steps=[[[p, "-"]], [], [], [[p, "+"]], [], []],
        states=[closed, [], [], cells(3), [], [], closed],
        checkpoints=[6] if returning else [3, 6],
        cycles=3 if returning else 1,
    )


def run(root):
    root.mkdir(parents=True)
    phases = Counter()
    returns = Counter()
    winners = []
    errors = Counter()
    modes = (D, U, SCULK, TUNED, STONE, WOOL)
    for chunk in batched(
        product((SCULK, TUNED, STONE, WOOL), modes + (edge.SENSORS[1],), modes, REPEAT),
        32,
    ):
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        check = []
        for config, result in zip(chunk, batch([trial(e) for e in chunk]), strict=True):
            tag, m = metric(result)
            phases[tag] += 1
            if tag == "error":
                errors[result["reason"]] += 1
            if tag == "opened" or (tag == "quiet" and len(m[0]) >= 4):
                check.append((config, m))
        for (config, m), r in zip(
            check, batch([trial(e, True) for e, _ in check]), strict=True
        ):
            returns[r.get("reason", r["status"])] += 1
            if r["status"] == "matched":
                winners.append(dict(config=config, first_open=m, returns=r["checked"]))
    report = dict(
        phases=dict(phases), returns=dict(returns), errors=dict(errors), winners=winners
    )
    v.c.dump(root / "bridge.json", report)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    print(run(p.parse_args().out))
