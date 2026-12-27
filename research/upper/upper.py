"""Drive the rear of the upper stack from the existing side switch."""

import argparse
from collections import Counter
from itertools import batched, product
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "passive"))
from prune import batch, h, program, v  # noqa: E402

OPEN = "F+ F-1 F+H+5 H-F-6 F+3 F-1 H+3 H- F!"
CLOSE = "F! H+1 H-2 F+1 F-"
INITIAL_CLOSE = "F! H+1 H-3 F+4 F- F!"


def design(opening=OPEN, closing=CLOSE, delay=8, repeaters=(1, 1), passive=True):
    d = program()
    q = list(h.CONTROLS["R"][:2])
    d["ports"] = [port for port in d["ports"] if port[0] != q]
    del d["levers"]["2,8"]

    def layout(grid):
        g = {(x, y): b for x, y, b in grid}
        g[2, 8] = g[5, 8] = v.STONE
        g[5, 7] = ("minecraft:observer[facing=down,powered=false]"
                   if passive else "minecraft:glass")
        for x, ticks in zip((3, 4), repeaters, strict=True):
            g[x, 7] = "minecraft:glass"
            g[x, 8] = (
                f"minecraft:repeater[delay={ticks},facing=east,locked=false,powered=false]"
            )
        return sorted([x, y, b] for (x, y), b in g.items())

    closed = layout(d["states"][0])
    opened = layout(d["states"][d["checkpoints"][0]])
    d.update(states=[closed], steps=[], durations=[], checkpoints=[])
    lower_open = h.REDUCED_OPEN[h.REDUCED_OPEN.index("Z+"):]
    lower_close = h.REDUCED_CLOSE.split(" F!")[0]
    for command, target in [
        (f"L! {opening} {lower_open}", opened),
        (f"{lower_close} {closing}", closed),
    ]:
        for actions, duration in h.steps(command, delay):
            d["steps"].append([[list(h.CONTROLS[k][:2]), op] for k, op in actions])
            d["durations"].append(duration)
            d["states"].append([])
        d["states"][-1] = target
        d["checkpoints"].append(len(d["steps"]))
    return d


def variants():
    for b, c, e, f in product((5, 6, 7), (2, 3, 4), (1, 2), (2, 3, 4)):
        op = f"F+ F-1 F+H+5 H-F-{b} F+{c} F-{e} H+{f} H- F!"
        yield "opening", op, design(opening=op, closing=INITIAL_CLOSE)
    for a, b, c in product((1, 2), range(1, 6), (1, 2, 3)):
        cl = f"F! H+{a} H-{b} F+{c} F-"
        yield "closing", cl, design(closing=cl)
    for pair in product(range(1, 5), repeat=2):
        yield "delays", str(pair), design(repeaters=pair)
    yield "control", "glass", design(passive=False)


def fixture(site, delay):
    d = design(delay=delay)
    levers = {}
    for name in "FHLZK":
        x, y, face, side = h.CONTROLS[name]
        levers[x, y, 0] = v.lever(face, side, name == "K")

    def grid(i):
        return levers | {(x, y, 0): b for x, y, b in d["states"][i]}

    events, frames = [], []
    t = 1
    for _ in range(3):
        for i, (actions, duration) in enumerate(zip(d["steps"], d["durations"], strict=True), 1):
            for (x, y), op in actions:
                for dt in range(2 if op == "!" else 1):
                    events.append(dict(tick=t + dt, pos=[x, y, 0], action="use"))
            t += duration
            if i in d["checkpoints"]:
                frames.append((t - 1, 15 if i == d["checkpoints"][0] else 24, grid(i)))
    name = f"upper_{site}_{delay}"
    return dict(
        name=name, id=name + "@r0", format=1, transform="r0", levels=v.c.STAGES,
        origin=v.ORIGINS[site], size=[6, 9, 1], margin=3, settle=1, ticks=t - 1,
        blocks=sorted([*p, b] for p, b in grid(0).items()),
        stimuli=sorted(events, key=lambda e: e["tick"]),
    ), frames


def run(root):
    root.mkdir(parents=True)
    counts, winners = {}, {}
    for rows in batched(variants(), 10):
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        for (group, label, d), r in zip(rows, batch([x[2] for x in rows]), strict=True):
            key = r.get("reason", r["status"])
            if key == "mismatch":
                key = "open" if r["stage"] == d["checkpoints"][0] else "reset"
            counts.setdefault(group, Counter())[key] += 1
            if key == "matched":
                winners.setdefault(group, []).append(label)
    folder = root / "fixtures"
    folder.mkdir()
    cases = [fixture(i, t) for i, t in product(range(2), (8, 10, 12))]
    for f, _ in cases:
        v.c.dump(folder / (f["id"] + ".json"), f)
    subprocess.run([v.BINARY.with_name("control_trace"), folder, root / "engine"], check=True)
    report = {}
    for f, frames in cases:
        tr = v.c.read(root / "engine" / (f["id"] + ".json"))
        row = v.score(f, frames, tr)
        row["first_cycle_rises"] = [
            [e["tick"], *e["pos"][:2]]
            for e in tr["entries"] if e["kind"] == "set" and e["tick"] <= frames[1][0]
            and e["pos"][1] >= 7 and "powered=true" in e["state"]
            and "lever" not in e["state"]
        ]
        report[f["name"]] = row
    v.c.dump(root / "report.json", dict(counts=counts, winners=winners, traces=report))
    print(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
