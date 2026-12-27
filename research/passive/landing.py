"""Test a trimmed controller with a stone or quartz hallway and a nearby lever."""

import corner
import stagger
from stagger import A, F
from rig import RING, require
from perimeter import STONE, QUARTZ

OPEN = [(1, A), (2, F), (19, A), (22, F), (35, A), (42, F)]
NOISE = (1, 4, 1)
WALL = {(x + 2, y + 1, z) for x, y in RING for z in range(7) if z != 3}


def trimmed(build, lever):
    gs = stagger.grids(build, lever)
    for g in gs:
        del g[3, 6, 0], g[6, 8, 0]
        g[10, 6, 0] = STONE
    return gs


def cases(build, lever):
    for panel in (STONE, QUARTZ):
        tag = "landing_" + panel.split(":")[1]
        for f, frames in corner.trials(
            *trimmed(build, lever), tag, OPEN, stagger.CLOSE, 40, 9
        ):

            def surround(g, opened):
                result = {
                    (x, y, 3): panel if block == STONE else block
                    for (x, y, z), block in g.items()
                }
                result.update({q: panel for q in WALL})
                result[1, 3, 1] = "minecraft:glass"
                result[NOISE] = lever("floor", "east", opened)
                return result

            f["size"] = [11, 9, 7]
            for event in f["stimuli"]:
                event["pos"][2] = 3
            start = 0
            for t, k, g in frames:
                f["stimuli"].append(
                    dict(
                        tick=start + (68 if k == 15 else 31),
                        pos=list(NOISE),
                        action="use",
                    )
                )
                start = t
            f["stimuli"].sort(key=lambda e: e["tick"])
            frames = [(t, k, surround(g, k == 15)) for t, k, g in frames]
            f["blocks"] = sorted([*q, s] for q, s in frames[1][2].items())
            yield f, frames


def grade(f, frames, tr, score):
    panel = QUARTZ if "quartz" in f["name"] else STONE
    row = stagger.grade(f, frames, tr, score, depth=3, panel=panel)
    require(all(g.get(q) == panel for _, _, g in frames for q in WALL), "hallway")
    require(
        all(
            e["pos"][2] == 3 or tuple(e["pos"]) == NOISE
            for e in tr["entries"]
            if e["kind"] == "set"
        ),
        "wall write",
    )
    uses = [e["tick"] for e in f["stimuli"] if tuple(e["pos"]) == NOISE]
    require(len(uses) == 6, "disturbance count")
    last = 0
    for t, _, _ in frames:
        u = next(x for x in uses if last < x <= t)
        require(
            not any(
                e["kind"] == "set" and e["pos"][2] == 3 and u <= e["tick"] <= t
                for e in tr["entries"]
            ),
            "reaction during rest",
        )
        last = t
    return row | dict(disturbances=len(uses), wall_cells=len(WALL))
