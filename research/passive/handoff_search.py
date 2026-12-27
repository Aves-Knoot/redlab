"""Recover the handoff by searching between specified panel positions in 6×9."""

import argparse
from pathlib import Path
import verify as v
from verify import handoff as h
from probe import batch

# Each row gives participating levers, short delays, simultaneous moves,
# and the next stone displacements. The hardware at a boundary is at rest.
SECTIONS = [
    ("L", [], False, [(3, 3, 4, 3)]),
    ("FRT", [1, 2, 3], True, [(1, 5, 3, 6)]),
    ("FRT", [1, 2, 3], True, [(1, 4, 1, 6)]),
    ("UH", [], True, [(2, 5, 2, 6), (3, 5, 4, 5), (3, 4, 4, 4)]),
    ("KZA", [1, 2, 3, 4], True, [(1, 3, 1, 2), (2, 3, 2, 2)]),
    ("KZA", [1, 2, 3, 4], True, [(2, 2, 3, 2), (2, 4, 2, 2)]),
    ("KZA", [1, 2, 3, 4], True, [(2, 2, 2, 4), (3, 2, 2, 3), (1, 2, 1, 3)]),
    ("L", [], False, [(4, 3, 3, 3)]),
    ("UH", [1, 2], True, [(2, 6, 2, 5), (4, 5, 3, 5), (4, 4, 3, 4)]),
    ("FRT", [], False, [(1, 6, 1, 5)]),
    ("FRT", [], False, [(3, 6, 1, 6)]),
    ("FRT", [], False, [(1, 5, 1, 4), (1, 6, 1, 5)]),
]


def trial():
    grids = []
    grid = h.grid(h.CLOSED, v.lever)

    def save():
        grids.append(
            sorted(
                [x, y, b]
                for (x, y, z), b in grid.items()
                if not b.startswith("minecraft:lever[")
            )
        )

    save()
    for i, (_, _, _, changes) in enumerate(SECTIONS, 1):
        if i == 6:
            del grid[3, 2, 0]
            grid[4, 2, 0] = grid[4, 2, 0].replace("true", "false")
        for x, y, u, w in changes:
            v.require(
                (u, w, 0) not in grid and grid[x, y, 0] == v.STONE, "stone transfer"
            )
            grid[u, w, 0] = grid.pop((x, y, 0))
        if i == 7:
            grid[3, 2, 0] = "minecraft:piston_head[facing=west,short=false,type=sticky]"
            grid[4, 2, 0] = grid[4, 2, 0].replace("false", "true")
        if i == 6:
            v.require(grid == h.grid(h.OPEN, v.lever), "open target")
        save()
    v.require(grids[-1] == grids[0], "reset target")
    ports = []
    levers = {}
    for k, (x, y, face, d) in h.CONTROLS.items():
        mount = face if face != "wall" else d
        dx, dy = {"floor": (0, -1), "ceiling": (0, 1), "west": (1, 0), "east": (-1, 0)}[
            mount
        ]
        ports.append([[x, y], [x + dx, y + dy], k == "K"])
        levers[f"{x},{y}"] = mount
    return dict(
        states=grids,
        ports=ports,
        levers=levers,
        steps=[[] for _ in SECTIONS],
        delay=8,
        pulse=1,
        cycles=3,
        bounds=[6, 9],
    )


def recover(root):
    ref = trial()
    routes = []
    for i, (keys, short, pairs, _) in enumerate(SECTIONS):
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        job = dict(
            ref,
            route={
                "from": i,
                "to": i + 1,
                "controls": [h.CONTROLS[k][:2] for k in keys],
                "short": short,
                "pairs": pairs,
                "limit": 900,
                "depth": 8,
            },
        )
        (result,) = batch([job])

        routes.append(result)
    v.c.dump(root / "routes.json", routes)
    if any(r["status"] != "reached" for r in routes):
        raise ValueError("unreached section")
    d = dict(ref, states=[ref["states"][0]], steps=[], durations=[], checkpoints=[])
    for i, r in enumerate(routes, 1):
        for actions, ticks in r["path"]:
            d["steps"].append(actions)
            d["durations"].append(ticks)
            d["states"].append([])
        d["states"][-1] = ref["states"][i]
        d["checkpoints"].append(len(d["steps"]))
    (result,) = batch([d])
    v.c.dump(root / "drive.json", d)
    v.c.dump(root / "replay.json", result)
    v.require(result["status"] == "matched", "continuous replay")
    return d, routes, result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    root = p.parse_args().out
    root.mkdir(parents=True)
    recover(root)
