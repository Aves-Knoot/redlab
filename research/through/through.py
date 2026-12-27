"""Opposed vertical stacks, with or without the right panel bank."""

import argparse
from itertools import product
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "passive"))
import verify  # noqa: E402
from opposed import monitor, ORIGINS, require  # noqa: E402
from split import BIN, encode, mechanism  # noqa: E402

# Local horizontal and vertical coordinates. Uppercase denotes the upper stack.
# Each entry gives the switch location, mount and supporting block location.
MOUNTS = {
    "r": (0, 0, "ceiling", 0, 1),
    "f": (0, 2, "floor", 0, 1),
    "p": (3, 1, "floor", 3, 0),
    "s": (4, 1, "floor", 4, 0),
    "a": (5, 1, "floor", 5, 0),
    "R": (1, 8, "wall", 0, 8),
    "F": (3, 7, "ceiling", 3, 8),
    "P": (4, 7, "ceiling", 4, 8),
}
STAGES = (
    "Ff Ff Pp Pp Rr f f Rr Ff Ff a s s Wp Wp Wp! Fsf! a Rr Rr Pp Rr Rr Pp"
).split()


def build(site, h, full=True, cycles=3, rise=1, retry=3, finish=True):
    """Use h ticks per stage. Offsets within stages are zero-based."""
    plane = int(full)
    _, _, _, states = mechanism("FPRFS")

    def mechanical(stage):
        return {
            (plane, y, z): b.replace("west", "north")
            for z, y, b in encode(states[stage])
            if full or not (3 <= y <= 5 and z >= 3)
        }

    g = {}
    controls = {}
    for key, (z, y, face, u, v) in MOUNTS.items():
        g[plane, v, u] = "minecraft:glass"
        controls[key] = (plane, y, z)
        g[plane, y, z] = verify.lever(face, "south", key == "a")
    # f uses a glass pad below the switch to update the front via QC.
    if full:
        controls["W"] = (0, 5, 5)
        g[0, 5, 5] = verify.lever("floor", "south", False)
        g[0, 4, 5] = "minecraft:stone"
    blocks = sorted([*p, b] for p, b in (mechanical(0) | g).items())
    events, frames = [], []
    for i in range(cycles * len(STAGES)):
        stage = i % 24 + 1
        spec = STAGES[stage - 1]
        steps = [(0, spec.rstrip("!"))]
        if spec.endswith("!"):
            steps.append((1, spec[:-1]))
        if stage == 5:
            steps.append((rise, "F"))
        if stage == 7:
            steps.append((0, "F"))
        if stage == 8:
            steps.extend([(retry, "R"), (retry + 3, "R")])
        if stage == 24:
            steps.extend([(0, "FR"), (1, "FR")])
            if finish:
                steps.extend([(5, "F"), (6, "F")])
        for offset, keys in steps:
            require(0 <= offset < h, "stage overflow")
            for key in keys:
                if key == "W" and not full:
                    continue
                p = controls[key]
                events.append(dict(tick=i * h + 1 + offset, pos=list(p), action="use"))
                g[p] = (g[p].replace("true", "false") if "true" in g[p]
                        else g[p].replace("false", "true"))
        if stage in (4, 15, 24):
            frames.append(((i + 1) * h, stage, g | mechanical(stage)))
    name = f"through_{int(full)}_{site}_{h}"
    return dict(
        format=1, id=name + "@r0", name=name, transform="r0",
        levels=verify.c.STAGES, size=[plane + 1, 9, 6], origin=ORIGINS[site],
        margin=3, settle=1, ticks=cycles * h * 24, blocks=blocks, stimuli=events,
    ), frames


def cases():
    for site, h, full in product(range(2), (10, 12), (False, True)):
        yield build(site, h, full)


def observe():
    s = monitor()
    for old, new in [
        ("origin.offset(width+1,10,2)", "origin.offset(width+1,10,7)"),
        ("origin.offset(2,2,-1),origin.offset(4,4,5)",
         "origin.offset(width-4,3,1),origin.offset(width+2,5,3)"),
        ("for (int x=0; x<width; x++) for (int y=0; y<9; y++)",
         "for (int y=0; y<9; y++) for (int z=0; z<6; z++)"),
        ("origin.offset(x,y,2)", "origin.offset(width-1,y,z)"),
        ("row.add(x); row.add(y); row.add(2);", "row.add(width-1); row.add(y); row.add(z);"),
    ]:
        require(s.count(old) == 1, "monitor drift")
        s = s.replace(old, new)
    return s


def score(f, frames, tr):
    require("unsupported" not in tr, "unsupported")
    require(tr["fixture"] == f["id"] and tr["origin"] == f["origin"]
            and tr["ticks"] == f["ticks"], "identity")
    require(sorted(tr["initial"]) == f["blocks"], "setup")
    grid = {tuple(row[:3]): row[3] for row in tr["initial"]}
    initial = grid.copy()
    clicks, opens = [], []
    writes = last = 0
    it = iter(frames)
    frame = next(it)
    for e in tr["entries"] + [dict(kind="end", tick=f["ticks"] + 1)]:
        t = e["tick"]
        require(last <= t <= f["ticks"] + 1, "order")
        last = t
        while frame and frame[0] < t:
            tick, stage, target = frame
            delta = [p for p in sorted(set(target) | set(grid)) if target.get(p) != grid.get(p)]
            require(not delta, f"stage {stage} differs at {delta}")
            if stage == 15:
                horizontal = 0 if f["size"][0] == 6 else 2
                require(all((p[horizontal], p[1]) not in verify.opposed.HOLE for p in grid), "opening")
                opens.append(tick)
            if stage == 24:
                require(grid == initial, "reset")
            frame = next(it, None)
        if e["kind"] == "set":
            writes += 1
            p = tuple(e["pos"])
            require(all(0 <= x < n for x, n in zip(p, f["size"], strict=True)), "escape")
            if e["state"].startswith("minecraft:lever["):
                clicks.append((t, list(p)))
            if e["state"] == "minecraft:air":
                grid.pop(p, None)
            else:
                grid[p] = e["state"]
    require(clicks == [(e["tick"], e["pos"]) for e in f["stimuli"]], "uses")
    require(frame is None and grid == initial and opens, "incomplete")
    return dict(uses=len(clicks), opens=opens, stages=len(frames),
                events=len(tr["entries"]), writes=writes)


def run(root):
    folder = root / "fixtures"
    folder.mkdir(parents=True)
    for f, _ in cases():
        verify.c.dump(folder / (f["id"] + ".json"), f)
    subprocess.run([BIN, folder, root / "engine"], check=True)
    report = {}
    for f, frames in cases():
        tr = json.loads((root / "engine" / (f["id"] + ".json")).read_bytes())
        report[f["name"]] = score(f, frames, tr)
    verify.c.dump(root / "report.json", report)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    run(ap.parse_args().out)
