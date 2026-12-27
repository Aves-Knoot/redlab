"""Trigger the side bank and corner piston on separate observer outputs."""

from flight import A
from rig import require
import flight
import corner
import perimeter as p

F = (10, 5)
PADS = {A: flight.PADS[A], F: ((10, 6), "ceiling")}
OPEN = [(1, A), (2, F), (19, A), (22, F), (37, A), (43, F)]
CLOSE = [(1, F), (5, F), (8, A), (11, F)]


def grids(build, lever):
    pair = flight.grids(build, lever)
    for powered, g in zip((False, True), pair, strict=True):
        g[8, 5, 0] = p.STONE
        g[9, 5, 0] = p.observer("east")
        g[8, 6, 0] = p.observer("east")
        g[9, 6, 0] = g[10, 6, 0] = p.DROPPER.replace("false", str(powered).lower())
        g[10, 5, 0] = lever("ceiling", "east", powered)
    return pair


def cases(build, lever):
    for f, frames in corner.trials(*grids(build, lever), "stagger", OPEN, CLOSE, 40, 9):
        f["size"] = [11, 9, 1]
        yield f, frames


def grade(f, frames, tr, score, depth=0, panel=p.STONE):
    row = flight.grade(f, frames, tr, score, depth, panel)
    inputs = [e["tick"] for e in f["stimuli"] if e["pos"] == [*F, depth]]
    for x, y in [(9, 5), (8, 6)]:
        changes = [
            (e["tick"], "powered=true" in e["state"])
            for e in tr["entries"]
            if e["kind"] == "set" and e["pos"] == [x, y, depth]
        ]
        require(
            len(inputs) == 18
            and changes
            == [(t + d, on) for t in inputs for d, on in ((1, True), (3, False))],
            "side pulse",
        )
    row["pulses"] = [t + 1 for t in inputs]
    return row
