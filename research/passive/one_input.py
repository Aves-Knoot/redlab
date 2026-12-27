"""Try one switch action per transition in the nearly full 6×9×1 box."""

import argparse
from collections import Counter
from itertools import product, batched, chain
from pathlib import Path

from reduce_coupled import POS, KEYS, make, v, batch

SCULK = "sculk_sensor[power=0,sculk_sensor_phase=inactive,waterlogged=false]"
TUNED = "calibrated_sculk_sensor[facing=north,power=0,sculk_sensor_phase=inactive,waterlogged=false]"
CHOICES = (
    None,
    "stone",
    "redstone_block",
    "redstone_lamp[lit=false]",
    "note_block[instrument=harp,note=0,powered=false]",
    SCULK,
    TUNED,
) + tuple(
    f"observer[facing={side},powered=false]" for side in ("east", "west", "up", "down")
)
CORNER = (
    None,
    "stone",
    "redstone_block",
    SCULK,
    TUNED,
    "observer[facing=up,powered=false]",
)
HOLE = set(product(range(1, 4), range(3, 6)))
TORCH = "redstone_wall_torch[facing=west,lit=true]"


def trial(k, i, j, c):
    f = make([])
    a, b = [POS[key] for key in KEYS if key != k]
    p = POS[k]
    f["ports"] = [q for q in f["ports"] if tuple(q[0]) == p]
    f["levers"] = {f"{p[0]},{p[1]}": "ceiling"}
    closed, opened = f["states"][0], f["states"][80]
    for g in (closed, opened):
        for pos, block in [
            (a, CHOICES[i]),
            (b, TORCH if j == len(CHOICES) else CHOICES[j]),
            ((5, 0), CORNER[c]),
        ]:
            if block:
                g.append([*pos, "minecraft:" + block])
    f.update(
        steps=[
            [[p, "-" if k == "K" else "+"]],
            [],
            [],
            [[p, "+" if k == "K" else "-"]],
            [],
            [],
        ],
        states=[closed, [], [], opened, [], [], closed],
        durations=[40] * 6,
        checkpoints=[3, 6],
    )
    return f


def grade(r):
    if r["status"] == "matched":
        return "matched", 9
    if r["status"] == "error":
        if r["reason"] == "motion outside bounds":
            return "escape", None
        return "error", None
    if r["status"] != "mismatch":
        return r["status"], None
    if r["stage"] == 0:
        return "setup", None
    if r["stage"] != 3 or r["cycle"] != 1:
        return "later", None
    wrong = {tuple(p[:2]) for p, goal, actual in r["diff"]}
    return "opening", 9 - len(wrong & HOLE)


def run(root):
    root.mkdir(parents=True)
    counts = Counter()
    panels = {k: Counter() for k in KEYS}
    errors = Counter()
    witnesses = {}
    hits = []
    specs = product(KEYS, range(len(CHOICES)), range(len(CHOICES)), range(len(CORNER)))
    # With F or H retained, K's support must still start powered.
    extra = ((k, i, len(CHOICES), 1) for k, i in product("FH", range(len(CHOICES))))
    for cases in batched(chain(specs, extra), 40):
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        for case, r in zip(cases, batch([trial(*e) for e in cases]), strict=True):
            stage, n = grade(r)
            counts[stage] += 1
            if stage == "error":
                errors[r["reason"]] += 1
            if stage == "matched":
                hits.append(case)
            if n is not None:
                panels[case[0]][n] += 1
            group = f"{stage}_{case[0]}_{n}"
            witnesses.setdefault(group, {"case": case, "result": r})
    report = dict(
        counts=dict(counts),
        panels={k: dict(d) for k, d in panels.items()},
        errors=dict(errors),
        hits=hits,
        witnesses=witnesses,
    )
    v.c.dump(root / "one_input.json", report)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    report = run(p.parse_args().out)
    print(report["counts"], report["panels"], report["errors"])
