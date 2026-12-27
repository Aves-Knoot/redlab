"""Two opposite double extenders and one mobile parking piston in a 6x9 plane."""

import argparse
from collections import Counter
from itertools import product, batched
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "drives"))
from probe import encode  # noqa: E402
from solve import D, STONE, advance, frame, receivers  # noqa: E402

BIN = (
    Path(os.environ.get("CARGO_TARGET_DIR", HERE.parents[1] / "target"))
    / "release/examples/control_trace"
)
BOUNDS = set(product(range(6), range(9)))
HOLE = set(product(range(1, 4), range(3, 6)))
INITIAL = {p: STONE for p in HOLE | {(0, 3), (0, 4), (0, 5)}}
INITIAL.update(
    {
        (1, 0): "u",
        (1, 1): "u",
        (2, 1): "u",
        (3, 2): "w",
        (1, 7): "d",
        (5, 3): "w",
        (5, 4): "w",
        (5, 5): "w",
        (2, 8): "d",
        (2, 7): "d",
        (4, 6): "w",
        (5, 2): "W",
        (4, 2): "*",
    }
)
# F includes both locations of each traveling front. S acts when the lower
# pocket piston has been pulled back by the shuttle. A is initially held.
SITES = {
    "F": ((1, 1), (1, 2), (2, 7), (2, 6)),
    "P": ((3, 2), (4, 6)),
    "R": ((1, 0), (2, 8)),
    "S": ((4, 2),),
    "B": ((2, 1), (1, 7), (5, 3), (5, 4), (5, 5)),
    "A": ((5, 2),),
}
OPEN = "F+ F- P+ P- R+ F+ F- R- F+ F- A- S+ S- B+ B-".split()
CLOSE = "B! S! A+ R+ R- P+ R+ R- P-".split()
SOURCE = "FPRSB"


def partitions(prefix=""):
    if len(prefix) == len(SOURCE):
        yield prefix
        return
    for c in SOURCE[: len(set(prefix)) + 1]:
        yield from partitions(prefix + c)


def split_groups(key):
    return {
        k: tuple(p for a, b in zip(SOURCE + "A", key + "A") if b == k for p in SITES[a])
        for k in sorted(set(key + "A"))
    }


def mechanism(key):
    groups = split_groups(key)
    rename = dict(zip(SOURCE + "A", key + "A"))
    states = [INITIAL]
    commands = []
    active = {"A"}
    actions = []
    for i, (k, op) in enumerate(OPEN + CLOSE, 1):
        k = rename[k]
        if (k in active) != (op == "-"):
            return None
        if op == "+":
            active.add(k)
        if op == "-":
            active.remove(k)
        state = states[-1]
        command = []
        for p in sorted(groups[k], key=lambda p: p[::-1], reverse=True):
            b = state.get(p, ".")
            if b.lower() not in D:
                continue
            a = (*p, op)
            state = advance(state, a, BOUNDS)
            if state is None:
                return None
            command.append(a)
        if i == len(OPEN) and (
            set(state) & HOLE or any(state.get(p) != STONE for p in frame(HOLE))
        ):
            return None
        commands.append((k, op))
        actions.append(command)
        states.append(state)
    if states[-1] != INITIAL or active != {"A"}:
        return None
    return groups, commands, actions, states


def rotate(p, turn):
    x, y = p
    return [(x, y), (8 - y, x), (5 - x, 8 - y), (y, 5 - x)][turn]


def rotated(s, turn):
    def symbol(k):
        if k.lower() not in D:
            return k
        c = "euwd"[("euwd".index(k.lower()) + turn) % 4]
        return c.upper() if k.isupper() else c

    return {rotate(p, turn): symbol(k) for p, k in s.items()}


def blocked(states, turn):
    """Geometric deficit, allowing even the most optimistic effective direction."""
    worlds = [rotated(s, turn) for s in states]
    unseen = {rotate(p, turn) for points in SITES.values() for p in points}
    blank = {rotate(p, turn) for p in BOUNDS} - set().union(*worlds)
    for q, d, w in product(blank, D.values(), worlds):
        r = (q[0] + d[0], q[1] + d[1])
        unseen -= receivers(w, q, r).keys()
    return sorted(unseen)


def swept(actions):
    s = INITIAL
    states = [s]
    for segment in actions:
        for x, y, op in segment:
            if op == "!":
                states.append(advance(s, (x, y, "+"), BOUNDS))
            s = advance(s, (x, y, op), BOUNDS)
            states.append(s)
    return states


def trial(
    key="FPRFS",
    turn=0,
    reverse=True,
    delay=6,
    pulse=1,
    omit=(),
    cycles=1,
    origin=(0, 100, 0),
):
    groups, commands, actions, states = mechanism(key)
    blocks = [(x, y, 2, b) for x, y, b in encode(rotated(INITIAL, turn))]
    for k, pts in groups.items():
        for p in pts:
            if p in omit:
                continue
            x, y = rotate(p, turn)
            on = "true" if k == "A" else "false"
            blocks.extend(
                [
                    (x, y, 1, f"minecraft:lever[face=wall,facing=south,powered={on}]"),
                    (x, y, 0, "minecraft:stone"),
                ]
            )
    stimuli = []
    for i, (k, op) in enumerate(commands * cycles):
        pts = [rotate(p, turn) for p in groups[k] if p not in omit]
        for offset in [1, 1 + pulse] if op == "!" else [1]:
            for x, y in sorted(pts, key=lambda p: p[::-1], reverse=reverse):
                stimuli.append(
                    dict(tick=i * delay + offset, pos=[x, y, 1], action="use")
                )
    return dict(
        format=1,
        id="split@r0",
        name="split",
        transform="r0",
        levels=["state", "phase", "order"],
        size=[9, 6, 3] if turn % 2 else [6, 9, 3],
        origin=list(origin),
        margin=3,
        settle=4,
        ticks=len(commands) * cycles * delay,
        blocks=sorted([list(b) for b in blocks]),
        stimuli=stimuli,
    ), [
        {(x, y, 2): b for x, y, b in encode(rotated(s, turn))} for s in states[1:]
    ] * cycles


def score(f, frames, tr):
    if "unsupported" in tr:
        return dict(status="unsupported", error=tr["unsupported"])
    if (
        tr["fixture"] != f["id"]
        or tr["origin"] != f["origin"]
        or tr["ticks"] != f["ticks"]
    ):
        raise ValueError("mismatched trace")
    if sorted(tr["initial"]) != f["blocks"]:
        return dict(status="setup")
    world = {tuple(p[:3]): p[3] for p in tr["initial"]}
    static = {p: b for p, b in world.items() if p[2] < 2}
    writes = [e for e in tr["entries"] if e["kind"] == "set"]
    uses = [
        (e["tick"], e["pos"])
        for e in writes
        if e["state"].startswith("minecraft:lever[")
    ]
    if uses != [(e["tick"], e["pos"]) for e in f["stimuli"]]:
        return dict(status="input")
    j = i = 0
    bad = []
    for n, expected in enumerate(frames, 1):
        deadline = n * f["ticks"] // len(frames)
        while j < len(writes) and writes[j]["tick"] <= deadline:
            event = writes[j]
            p = tuple(event["pos"])
            if event["state"] == "minecraft:air":
                world.pop(p, None)
            elif all(0 <= x < t for x, t in zip(p, f["size"])):
                world[p] = event["state"]
            else:
                return dict(status="escape", tick=event["tick"])
            j += 1
        while i < len(uses) and uses[i][0] <= deadline:
            p = tuple(uses[i][1])
            static[p] = (
                static[p].replace("true", "false")
                if "true" in static[p]
                else static[p].replace("false", "true")
            )
            i += 1
        if world != static | expected:
            bad.append(n)
    if bad:
        return dict(status="mismatch", stages=bad)
    return dict(status="matched", events=len(tr["entries"]), checks=len(frames), uses=i)


def batch(dest, configs):
    for cases in batched(configs, 8):
        with tempfile.TemporaryDirectory(dir=dest) as td:
            src, out = Path(td) / "fixtures", Path(td) / "engine"
            src.mkdir()
            trials = [trial(**params) for params in cases]
            for i, (f, _) in enumerate(trials):
                (src / f"{i}.json").write_text(json.dumps(f))
            subprocess.run([BIN, src, out], check=True)
            for i, (f, expected) in enumerate(trials):
                tr = json.loads((out / f"{i}.json").read_bytes())
                yield dict(config=cases[i], **score(f, expected, tr))


def run(out):
    out.mkdir(parents=True)
    patterns = list(partitions())
    valid = [k for k in patterns if mechanism(k)]
    omit = [
        (),
        *((p,) for pts in SITES.values() for p in pts if p != (5, 2)),
        ((5, 3), (5, 4)),
    ]
    runs = list(
        batch(
            out,
            [
                dict(key=k, turn=r, reverse=rev)
                for k, r, rev in product(valid, range(4), [True, False])
            ],
        )
    )
    singles = list(
        batch(out, [dict(key=k, omit=skip) for k, skip in product(valid, omit)])
    )
    viable = [row["config"] for row in singles if row["status"] == "matched"]
    key = min(
        viable, key=lambda row: (len(set(row["key"])), -len(row["omit"]), row["omit"])
    )
    matrix = list(
        batch(
            out,
            [
                dict(**key, origin=p, delay=d, pulse=t, cycles=3)
                for p, d, t in product([(0, 100, 0), (15, 100, -1)], [4, 6, 8], [1, 2])
            ],
        )
    )
    groups, commands, actions, states = mechanism(key["key"])
    data = dict(
        controller=key,
        sites=groups,
        commands=commands,
        actions=actions,
        initial=encode(INITIAL),
        opening_stage=len(OPEN),
        opened=encode(states[len(OPEN)]),
        aperture=sorted(HOLE),
        frame=sorted(frame(HOLE)),
        unreachable_by_turn=[blocked(swept(actions), r) for r in range(4)],
    )
    winner = next(
        row
        for row in matrix
        if row["status"] == "matched" and row["config"]["delay"] == 6
    )
    report = dict(
        patterns=patterns,
        mechanical=valid,
        turns=runs,
        omissions=singles,
        matrix=matrix,
    )
    for name, obj in [
        ("results", report),
        ("mechanism", data),
        ("fixture", trial(**winner["config"])[0]),
    ]:
        (out / (name + ".json")).write_text(
            json.dumps(obj, indent=2 if name != "fixture" else None) + "\n"
        )
    print(valid, key, Counter(row["status"] for row in matrix))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    run(ap.parse_args().out)
