"""Check the 288 archived rp56/rp63 survivors for location-sensitive behavior."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ROOT / "records/redstonepedia"
OFFSETS = json.loads((INPUTS / "offsets.json").read_bytes())
AIR = "minecraft:air"


def survivors():
    file = ROOT / "research/campaign/trials.jsonl.gz"
    digest = sha256()
    rows = []
    with gzip.open(file) as stream:
        for raw in stream:
            digest.update(raw)
            if b'"screened"' not in raw:
                continue
            key, target, gene, score, _ = json.loads(raw)
            if target in ("rp56", "rp63") and score["status"] == "screened":
                rows.append((key, target[2:], gene["edits"]))
    if digest.hexdigest() != "f0c5232edf6944452987d58b2856f2b8a38bc8cc73308df301feeb380363498d":
        raise ValueError("Wrong campaign table")
    if len({k for k, _, _ in rows}) != 288:
        raise ValueError("Wrong survivor set")
    return rows


def resolved(row, offset):
    key, label, edits = row
    layout = json.loads((INPUTS / label / "layout.json").read_bytes())
    ports = json.loads((INPUTS / label / "ports.json").read_bytes())
    grid = {(x, y, 0): layout["palette"][b] for y, (line,) in enumerate(layout["layers"])
            for x, b in enumerate(line) if b != "."}
    for x, y, state in edits:
        grid[x, y, 0] = state
    origin = [a+b for a, b in zip(ports["source_origin"], OFFSETS[offset])]
    name = f"probe{offset}_{key[:16]}"
    return dict(format=1, id=f"{name}@r0", name=name, transform="r0", ticks=192, settle=1,
                levels=["state", "phase", "order"], size=ports["size"], margin=5, origin=origin,
                blocks=sorted([*p, b] for p, b in grid.items() if b != AIR),
                stimuli=[dict(tick=t, action="use", pos=ports["lever"]) for t in (1, 49, 97, 145)])


def measure(f, trace):
    if trace.get("unsupported") or trace.get("fixture") != f["id"] or trace.get("origin") != f["origin"]:
        return "untested"
    if sorted(trace["initial"]) != f["blocks"]:
        return "setup"
    initial = {tuple(b[:3]): b[3] for b in trace["initial"]}
    material = initial[(2, 3, 0)]
    aperture = {(x, y, 0) for x in range(2, 5) for y in range(3, 6)}
    frame = {(x+dx, y+dy, z) for x, y, z in aperture
             for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - aperture
    world = initial.copy()
    events = iter(trace["entries"])
    event = next(events, None)
    for edge in range(4):
        while event and event["tick"] <= 48*(edge+1):
            if event["kind"] == "set":
                pos = tuple(event["pos"])
                if event["state"] == AIR:
                    world.pop(pos, None)
                else:
                    if any(x < 0 or x >= n for x, n in zip(pos, f["size"])):
                        return "outside"
                    world[pos] = event["state"]
            event = next(events, None)
        if edge % 2 == 0:
            if aperture.intersection(world):
                return "blocked"
            if any(world.get(p) != material for p in frame):
                return "frame"
        else:
            if any(world.get(p) != material for p in aperture):
                return "incomplete"
            if world != initial:
                return "reset"
    return "pass"


def sweep(engine, indices):
    rows = survivors()
    counts = {label: {i: Counter() for i in indices} for label in ("56", "63")}
    exceptions = []
    for first in range(0, len(rows), 8):
        for i in indices:
            with TemporaryDirectory() as tmp:
                src, out = Path(tmp) / "input", Path(tmp) / "output"
                src.mkdir()
                cases = []
                for row in rows[first:first+8]:
                    f = resolved(row, i)
                    name = f["id"]+".json"
                    (src / name).write_text(json.dumps(f))
                    cases.append((name, f, row))
                subprocess.run([engine, src, out], check=True)
                for name, f, row in cases:
                    status = measure(f, json.loads((out / name).read_bytes()))
                    counts[row[1]][i][status] += 1
                    if status != "pass":
                        exceptions.append(dict(id=row[0], label=row[1], edits=row[2], offset=i, result=status))
    return dict(kind="TickWright 26.3 simulator only", ticks=192, offsets=indices,
                counts=counts, exceptions=exceptions)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine", type=Path, default=ROOT / "target/release/examples/control_trace")
    p.add_argument("--offsets", type=int, nargs="+", default=[0, 1, 2, 3], choices=range(32))
    args = p.parse_args()
    print(json.dumps(sweep(args.engine.resolve(), args.offsets), indent=2))
