"""Screen physical repeater delays and simpler right-hand pulses on one layer."""

import argparse
from itertools import accumulate, product
from pathlib import Path
from collections import Counter
import verify as v
import outline
import perimeter as p
import riser
import valve
from crossfeed import A, F
from valve_search import plan, screen, batch


def rig(op=None, cl=None, ds=outline.DELAYS, dropper=False):
    initial, goal = valve.grids(v.build, v.lever)
    initial = outline.wire(
        initial,
        True,
        ds,
        p.DROPPER.replace("false", "true") if dropper else outline.NOTE,
    )
    goal = outline.wire(goal, False, ds, p.DROPPER if dropper else outline.NOTE)

    def shift(pg):
        return {(x + 2, y + 2): ts for (x, y), ts in pg.items()}

    return plan(
        initial,
        goal,
        [(shift(op or riser.opening(1)), 224), (shift(cl or riser.CLOSE), 96)],
        {(4, 2): ((3, 2), "east"), (8, 6): ((8, 7), "ceiling")},
        [9, 10],
    )


def trials():
    yield ("dropper",), rig(dropper=True)
    for ds in product(range(1, 5), repeat=6):
        if sum(ds) == 11:
            yield ("delay", *ds), rig(ds=ds)
    for w, g, t in product(range(1, 6), range(1, 9), range(1, 21)):
        pulses = [1 + i * (w + g) + j for i in range(3) for j in [0, w]]
        if t not in pulses:
            yield ("regular", w, g, t), rig(cl={F: pulses, A: [t]})
    for gaps, t in product(product((2, 4, 6), repeat=5), range(2, 15, 2)):
        pulses = list(accumulate(gaps, initial=1))
        yield ("close", *gaps, t), rig(cl={F: pulses, A: [t]})
        op = riser.opening(2)
        op[F] = pulses + op[F][6:]
        op[A][0] = t
        yield ("open", *gaps, t), rig(op=op)

    # Retest the opening with A on the same two-tick grid as F.
    for gaps, t in product(product((2, 4, 6), repeat=5), range(3, 16, 2)):
        pulses = list(accumulate(gaps, initial=1))
        if t in pulses:
            continue
        op = riser.opening(2)
        op[F] = pulses + op[F][6:]
        op[A][0] = t
        yield ("aligned", *gaps, t), rig(op=op)
    for last in (175, 177):
        yield ("burst", last), rig(*outline.pulse(last))
    for gaps in product((1, 2, 3, 4), repeat=5):
        burst = list(accumulate(gaps, initial=1))
        for t in range(6, 13):
            if t in burst:
                continue
            op, _ = outline.pulse(175)
            op[F][:6] = burst
            op[A][0] = t
            yield ("shared", *gaps, t), rig(op=op, cl={A: [t], F: burst})


def shorten(c):
    d = rig()
    a, b = d["checkpoints"]
    d["route"] = {
        "from": a,
        "to": b,
        "controls": [(8, 6)],
        "clocked": 94,
        "limit": 192,
        "fixed": [(c, (4, 2))],
        "depth": 4,
        "beam_seed": 3,
    }
    return d


def run(root):
    summary = {}
    for kind, data in screen(root, trials()).items():
        summary[kind] = {
            "counts": {k: len(rows) for k, rows in data.items()},
            "matched": data.get("matched", []),
        }
    routes = []
    for t in range(1, 17):
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        r = batch([shorten(t)])[0]
        v.require(r["status"] in ("miss", "reached"), str(r))
        routes.append(dict(floor=t, **r))
    summary["short"] = routes
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    root.mkdir(parents=True)
    report = run(root)
    v.c.dump(root / "report.json", report)
    for k, a in report.items():
        print(k, Counter(r["status"] for r in a) if k == "short" else a["counts"])
