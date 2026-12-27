"""Replayable timing search for one 3-high stone column driven by a single lever."""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path
import subprocess
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[2]
MOTOR = ROOT / "discoveries/down-double/best/layout.json"
SIZE = (3, 9, 4)
LEVER = (1, 8, 2)
FACE = {(0, y, 3) for y in (2, 3, 4)}
CARRIER = {(0, y, 2) for y in (3, 4)}
CLEAR = {(x, y, z) for x in (0, 1) for y in (2, 3, 4) for z in range(4)}
WIRE = "redstone_wire[east=side,north=side,power=0,south=side,west=side]"
BRANCH = [(1, 6, 1), (1, 6, 0), (2, 5, 0), (2, 4, 1), (2, 3, 2), (2, 2, 3), (1, 1, 3)]
WARMUP = 200
PERIOD = 20


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def save(file, obj):
    file.write_text(json.dumps(obj, indent=2) + "\n")


def circuit(source, hold, feed, lower, support):
    """Keep the top sensor. Add a two-row adhesive carrier behind the face."""
    cells = {(x, y + 4, z): source["palette"][c]
             for y, layer in enumerate(source["layers"])
             for z, row in enumerate(layer) for x, c in enumerate(row) if c != "."}

    def delay(direction, n):
        return f"repeater[delay={n},facing={direction},locked=false,powered=false]" if n else WIRE

    require(cells[0, 6, 2] == "smooth_stone" and len(cells) == 15, "wrong motor revision")
    cells[0, 8, 1] = delay("north", hold)
    cells[1, 8, 1] = delay("south", feed)
    cells[1, 5, 2] = support
    for y in [5, 6]:
        cells[0, y, 2] = "slime_block"
        cells[0, y, 3] = "stone"
    cells[0, 0, 3] = "sticky_piston[extended=false,facing=up]"
    cells[0, 1, 3] = "stone"
    for x, y, z in BRANCH:
        require((x, y, z) not in cells and (x, y-1, z) not in cells, "wiring collision")
        cells[x, y, z] = WIRE
        cells[x, y-1, z] = "stone"
    cells[1, 6, 1] = delay("south", lower)
    require(CLEAR.isdisjoint(cells), "static aperture obstruction")
    return cells


def fixture(cells):
    return dict(format=1, id="column@r0", name="column", transform="r0",
                levels=["state", "phase", "order"], origin=[0, 100, 0], margin=3,
                size=SIZE, ticks=4*PERIOD, settle=12,
                blocks=sorted([*p, "minecraft:"+b] for p, b in cells.items()),
                stimuli=[dict(tick=t, action="use", pos=LEVER) for t in range(1, 4*PERIOD, PERIOD)])


def scan(engine, dest, items):
    """One process per bounded batch. Do not keep large temporary event streams."""
    for group in itertools.batched(items, 10):
        with tempfile.TemporaryDirectory(dir=dest) as temp:
            inp, out = Path(temp) / "fixtures", Path(temp) / "engine"
            inp.mkdir()
            for i, (_, cells) in enumerate(group):
                save(inp / f'{i}.json', fixture(cells))
            subprocess.run([engine, inp, out], check=True)
            for i, (gene, cells) in enumerate(group):
                trace = json.loads((out / f'{i}.json').read_bytes())
                yield dict(gene=gene, **assess(trace, cells))


def assess(trace, cells):
    if "unsupported" in trace:
        return dict(status="unsupported", issue=trace["unsupported"])
    require(trace["ticks"] == 4*PERIOD and trace["origin"] == [0, 100, 0], "bad trace")
    initial = {tuple(p[:3]): p[3] for p in trace["initial"]}
    if initial.keys() != cells.keys():
        return dict(status="settle_occupancy")
    for pos, expected in cells.items():
        observed = initial[pos].removeprefix("minecraft:")
        if expected.startswith("redstone_wire["):
            if observed.startswith("redstone_wire[") and "power=0" in observed:
                continue
        if observed != expected:
            return dict(status="settle_state", pos=pos, expected=expected, observed=observed)
    state = initial.copy()
    if not CLEAR.isdisjoint(state):
        return dict(status="initial_obstruction")
    writes = iter(e for e in trace["entries"] if e["kind"] == "set")
    e = next(writes, None)
    worst = [0, 0]
    for phase in range(4):
        closing = phase % 2 == 0
        last_bad = 0
        for dt in range(1, PERIOD+1):
            while e and e['tick'] <= phase*PERIOD+dt:
                p = tuple(e["pos"])
                if e["state"] == "minecraft:air":
                    state.pop(p, None)
                else:
                    if not all(0 <= a < b for a, b in zip(p, SIZE)):
                        return dict(status="escape", tick=e["tick"], pos=p)
                    state[p] = e["state"]
                e = next(writes, None)
            if closing:
                ok = all(state.get(p) == "minecraft:stone" for p in FACE)
                ok &= all(state.get(p) == "minecraft:slime_block" for p in CARRIER)
                ok &= (CLEAR - FACE - CARRIER).isdisjoint(state)
                ok &= "powered=true" in state.get(LEVER, "")
            else:
                ok = state == initial
            if not ok:
                last_bad = dt
        if last_bad > PERIOD-3:
            if closing:
                target = {p: "minecraft:stone" for p in FACE}
                target.update({p: "minecraft:slime_block" for p in CARRIER})
                points = CLEAR
            else:
                target, points = initial, initial.keys() | state.keys()
            mismatch = sorted(p for p in points if target.get(p) != state.get(p))
            return dict(status="close" if closing else "reset", phase=phase,
                        face=[state.get(p, "air") for p in sorted(FACE)], mismatch=mismatch[:4])
        worst[phase % 2] = max(worst[phase % 2], last_bad+1)
    return dict(status="screened", close=worst[0], reset=worst[1])


def layout(cells):
    symbols = {b: c for b, c in zip(sorted(set(cells.values())), "ABCDEFGHIJKLMNOPQRSTUVWXYZ")}
    require(len(symbols) == len(set(cells.values())), "palette overflow")
    w, h, d = SIZE
    layers = [["".join(symbols.get(cells.get((x, y, z)), ".") for x in range(w))
               for z in range(d)] for y in range(h)]
    return dict(name="column", ticks=1, palette={v:k for k,v in symbols.items()}, layers=layers, stimuli=[])


def protocol(cells, interval, cycles):
    p = dict(name="column", inputs=[LEVER], warmup=WARMUP, construct=True, scaffold=True,
             cycles=cycles, interval=interval, on=[], off=[], before=[])
    for t in range(interval-2, interval+1):
        for pos in sorted(FACE):
            p["on"].append([t, pos, "stone"])
        for pos in sorted(CARRIER):
            p["on"].append([t, pos, "slime_block"])
        for pos in sorted(CLEAR - FACE - CARRIER):
            p["on"].append([t, pos, "air"])
        p["on"].append([t, LEVER, "lever[powered=true]"])
        for pos in itertools.product(*(range(n) for n in SIZE)):
            p["off"].append([t, pos, cells.get(pos, "air")])
    return p


def freeze(raw, cells):
    by = {}
    for e in raw["entries"]:
        if e["kind"] != "set" or e["tick"] > WARMUP:
            continue
        x, y, z = e["pos"]
        if e["state"] == "minecraft:air":
            by.pop((x,y-1,z), None)
        else:
            by[x,y-1,z] = e["state"].removeprefix("minecraft:")
    require(cells.keys() == by.keys(), "placement changed occupancy")
    for p, old in cells.items():
        if old.startswith("redstone_wire["):
            require(by[p].startswith("redstone_wire[") and "power=0" in by[p], "invalid dust")
        else:
            require(by[p] == old, f"placement changed a component at {p}")
    return by


def validate(redlab, path, test, out, matrix=False):
    cmd = [redlab,"validate",path,test,out] + (["--matrix"] if matrix else [])
    status = subprocess.run(cmd, capture_output=True, text=True)
    require((out/"results.json").exists(), status.stderr)
    scores = json.loads((out/"results.json").read_bytes())
    require(len(scores) == (16 if matrix else 1), "incomplete matrix")
    return status.returncode == 0, scores


def promote(redlab, dest, cells):
    # Check every non-wire design property. Learn only the placed dust shapes,
    # then repeat the entire build with those shapes made mandatory.
    loose = {p: ("redstone_wire[power=0]" if b.startswith("redstone_wire[") else b)
             for p, b in cells.items()}
    file = dest/"layout.json"
    test = dest/"trial.json"
    save(file, layout(loose))
    save(test, protocol(loose, PERIOD, 2))
    ok, rows = validate(redlab, file, test, dest/"trial")
    if not ok:
        return dict(rejected=rows[0]["engine"]["first_failure"])
    raw = json.loads((dest/"trial/engine/column_0@r0.json").read_bytes())
    exact = freeze(raw, cells)
    save(file, layout(exact))
    matrices = []
    for interval in [20, 28]:
        test = dest/f"interval-{interval}.json"
        save(test, protocol(exact, interval, 12))
        ok, rows = validate(redlab, file, test, dest/f"matrix-{interval}", True)
        if not ok:
            return dict(rejected=next(r["engine"]["first_failure"] for r in rows if r["engine"]["first_failure"]))
        matrices.append(dict(interval=interval, passed=len(rows),checks=sum(r["engine"]["total"] for r in rows)))
    shutil.copyfile(dest / "matrix-20/build.schem", dest / "build.schem")
    for ext in ("schem", "litematic", "nbt"):
        archive = dest / ("build." + ext)
        if ext != "schem":
            subprocess.run([redlab, "export", file, archive], check=True, capture_output=True)
        record = json.loads(subprocess.check_output([redlab, "import", archive]))
        body = record["fixture"]
        rebuilt = {(x, y, z): body["palette"][c]
                   for y, layer in enumerate(body["layers"])
                   for z, row in enumerate(layer) for x, c in enumerate(row) if c != "."}
        require(tuple(record["file_size"]) == SIZE and rebuilt == exact, f"{ext} round trip")
        if ext == "schem":
            save(dest / "materials.json", record["materials"])
    return dict(matrices=matrices)


def main(args):
    root = args.dest.resolve()
    root.mkdir(parents=True)
    source = json.loads(MOTOR.read_bytes())
    genes = list(itertools.product(range(1,5), range(5), range(5), ["obsidian","stone"]))
    results = list(scan(args.bin/"examples/control_trace", root, ((g,circuit(source,*g)) for g in genes)))
    with (root / "screen.jsonl").open("w") as out:
        for row in results:
            print(json.dumps(row, separators=(",", ":")), file=out)
    viable = sorted((r for r in results if r["status"] == "screened"),
                    key=lambda r:(r["close"]+r["reset"],r["close"],r["gene"]))
    counts = {s:sum(r["status"]==s for r in results) for s in sorted({r["status"] for r in results})}
    summary = dict(layouts=len(results), outcomes=counts, rejected=[])
    for i, row in enumerate(viable):
        dest = root/f"promote-{i}"
        dest.mkdir()
        cells = circuit(source,*row["gene"])
        score = promote(args.bin/"redlab", dest, cells)
        if "rejected" in score:
            summary["rejected"].append(dict(gene=row["gene"],**score))
            continue
        summary.update(winner=row,occupied=len(cells),size=SIZE,output=dest.name,**score)
        break
    save(root/"summary.json",summary)
    print(json.dumps(summary,indent=2))
    require("winner" in summary, "no verified simulation candidate")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--bin",type=Path,default=ROOT/"target/release")
    main(parser.parse_args())
