"""Test copies of the same timed signal at both switches of the twin fixture."""

import argparse
from itertools import product
from pathlib import Path

import verify as v
from cascade import FLOOR, LEFT, grids, case
from probe import batch


def request(lead, lag, segment=None):
    targets = grids(v.lever, True)
    start, stop = segment or (28, 0)

    def cells(g):
        return sorted([x, y, b] for (x, y, z), b in g.items() if "lever[" not in b)

    inputs = (LEFT, FLOOR)
    source, target = targets[start], targets[stop]
    follower = FLOOR if lead == LEFT else LEFT
    switches = (
        [(p, "+" if stop == 0 else "-") for p in inputs]
        if (start == 0 or stop == 0)
        else []
    )
    return dict(
        bounds=[7, 9],
        ports=[(p, (p[0], p[1] - 1), start == 0) for p in inputs],
        levers={"0,5": "ceiling", "4,1": "west"},
        states=[cells(source), cells(target), cells(source)],
        steps=[switches, []],
        delay=8,
        pulse=1,
        cycles=1,
        route={
            "from": 0,
            "to": 1,
            "controls": [lead],
            "delayed": (follower, lag),
            "depth": 8 if segment else 7,
            "clocked": 34 if segment else 42,
            "limit": 110 if segment else 160,
            "lookahead": True,
        },
    )


def cases(lever):
    for row in v.c.read(v.HERE / "cascade_search.json"):
        if row["status"] != "reached":
            continue
        lead = tuple(row["lead"])
        follow = LEFT if lead == FLOOR else FLOOR
        lag = row["lag"]
        f, frames = case(lever, 0, 24, True)
        name = f"echo_{lead[0]}_{lag}"
        events = []
        for cycle in range(3):
            start = cycle * (f["ticks"] // 3)
            opened = frames[cycle * 7 + 5][0]
            events.extend(e for e in f["stimuli"] if start < e["tick"] <= opened)
            for t in row["clicks"]:
                # The clocked search applies the delayed copy first on ties.
                for q, offset in ((follow, lag), (lead, 0)):
                    events.append(
                        dict(tick=opened + t + offset, pos=[*q, 0], action="use")
                    )
        events.sort(key=lambda e: (e["tick"], tuple(e["pos"][:2]) == lead))
        f.update(stimuli=events, name=name, id=name + "@r0")
        yield f, frames


def run(root):
    root.mkdir(parents=True)
    results = []
    for lead, lag in product((LEFT, FLOOR), range(9)):
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        row = batch([request(lead, lag)])[0]
        v.require(row["status"] in ("reached", "miss"), str(row))
        results.append(dict(lead=lead, lag=lag, **row))
        v.c.dump(root / "report.json", results)
        print(lead, lag, row.get("clicks"), row.get("closest"), flush=True)

    opening = []
    for r in results:
        if r["status"] != "reached":
            continue
        for segment in ((0, 9), (9, 10), (10, 13), (13, 20), (20, 28)):
            if (root / "STOP").exists():
                raise SystemExit("STOP")
            row = batch([request(tuple(r["lead"]), r["lag"], segment)])[0]
            v.require(row["status"] in ("reached", "miss"), str(row))
            opening.append(dict(lead=r["lead"], lag=r["lag"], segment=segment, **row))
            v.c.dump(root / "opening.json", opening)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    run(parser.parse_args().root)
