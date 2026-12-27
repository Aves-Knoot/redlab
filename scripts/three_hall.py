"""Replay the smooth-stone hallway around the imported upright 3×3 doors."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

import controls as c
from reload import read, dump, require, digest

ROOT = c.ROOT
WALL = "minecraft:smooth_stone"
QUARTZ = "minecraft:quartz_block"
ARCHIVE = ROOT / "evidence/controls.zip"


def baseline(z, key, origin):
    rep = json.loads(z.read("representatives.json"))[key]
    row = json.loads(z.read("results.json"))["results"][key]
    data = json.loads(z.read("vanilla/"+rep+".json"))
    data.update(fixture=key, origin=origin)
    require(sha256(c.compact(data)).hexdigest() == row["vanilla_sha256"], "baseline mismatch")
    return data


def surround(original, trace, ports):
    """The reference samples rest and every completed tick through one open-close cycle."""
    occupied = {tuple(b[:3]) for b in original["blocks"]}
    world = {tuple(b[:3]) for b in trace["initial"]}
    occupied.update(world)
    writes = iter(e for e in trace["entries"] if e["kind"] == "set")
    e = next(writes, None)
    for t in range(1, trace["probe"]["flips"][2]):
        while e and e["tick"] == t:
            p = tuple(e["pos"])
            if e["state"] == c.AIR:
                world.discard(p)
            else:
                world.add(p)
            e = next(writes, None)
        occupied.update(world)
    door, _, frame = c.geometry(ports)
    depth = [z for x, y, z in occupied | door]
    require(min(depth) == max(depth) == 0, "expected flat mechanism")
    ring = {(x, y, z) for x, y, _ in frame for z in range(-3, 4)}
    return sorted(ring - occupied)


def prepare(run, limit, variants):
    base = c.prepare(ROOT / "records/redstonepedia", run / "base", limit)
    out = run / "fixtures"
    out.mkdir()
    cases = {}
    with ZipFile(ARCHIVE) as z:
        for key, (label, f, ports, reported) in base.items():
            free = baseline(z, key, f["origin"])
            walls = surround(f, free, ports)
            require(len(walls) == 72 and all(z for x, y, z in walls), "unexpected surround")
            door, _, frame = c.geometry(ports)
            payload = {tuple(b[:3]) for b in f["blocks"] if b[3] == ports["door_state"]
                       and tuple(b[:3]) in door | frame}
            require(len(payload) == 12 and door <= payload, "expected twelve panel blocks")
            notes = [b[:3] for b in f["blocks"] if b[3].startswith("minecraft:note_block[")]
            require(all(sum(abs(a-b) for a,b in zip(note,p)) > 1 for note in notes for p in walls),
                    "neighbor shape recalculation required")
            for variant in variants:
                cap = variant in CAP_VARIANTS
                if cap and label != "56":
                    continue
                name = f["name"].replace("ctrl", variant)
                stem = name+"@r0"
                material = QUARTZ if variant.startswith("quartz") else ports["door_state"]
                states = [[x, y, z, material if (x,y,z) in payload else b] for x,y,z,b in f["blocks"]]
                blocks = states + [[*p, WALL] for p in walls]
                lever = ports["lever"]
                if cap:
                    require(lever == [3, 8, 0], "upper input moved")
                    for block in blocks:
                        if block[:3] == lever:
                            block[3] = "minecraft:stone"
                    if not variant.endswith("rep"):
                        lever = [3, 8, -1]
                        blocks.append([*lever, "minecraft:lever[face=wall,facing=north,powered=true]"])
                if variant.endswith("rep"):
                    if cap:
                        x, y = 3, 8
                    else:
                        for block in blocks:
                            if block[:3] == lever:
                                block[3] = block[3].replace("powered=true", "powered=false")
                        x, y = (3, 7) if label == "56" else (6, 8)
                    lever = [x, y, -2]
                    if (x, y-1, -1) not in walls:
                        blocks.append([x, y-1, -1, WALL])
                    if (x, y-1, -2) not in walls:
                        blocks.append([x, y-1, -2, WALL])
                    blocks += [[x, y, -1, "minecraft:repeater[delay=1,facing=north,locked=false,powered=true]"],
                               [*lever, "minecraft:lever[face=floor,facing=north,powered=true]"]]
                require(len({tuple(b[:3]) for b in blocks}) == len(blocks), "input overlap")
                fixture = dict(f, id=stem, name=name, blocks=blocks, lever=lever)
                dump(out / (stem+".json"), fixture)
                cases[stem] = (label, fixture, dict(ports, door_state=material, lever=lever), reported)
    return cases


def probe():
    """Do not issue placement self-updates to the test surround. Count entities each tick."""
    text = (ROOT / "scripts/ControlProbe.java.in").read_text()
    for old, new in [
        ("positions.add(p);", "if (p.getZ() == origin.getZ() || level.getBlockState(p).is(Blocks.REPEATER)) positions.add(p);"),
        ("origin.offset(-2,-2,-2),origin.offset(width+1,10,2)",
         "origin.offset(-2,-2,-5),origin.offset(width+1,10,5)"),
        ("details.add(\"entities\", occupants);", 'details.add("entities", occupants); details.add("each", each);'),
        ("int last = 0;", "int last = 0; final JsonArray each = new JsonArray();"),
        ("clear.add(passable);", "clear.add(passable); each.add(level.getEntitiesOfClass(Entity.class,box).size());"),
    ]:
        require(text.count(old) == 1, "control probe changed")
        text = text.replace(old, new)
    return text


def blockmap(grid):
    return {tuple(b[:3]): b[3] for b in grid}


def measure(trace, timed, ports, primary):
    """Separate aperture timing from restoration, walls, visibility and input timing."""
    aperture, rays, ring = c.geometry(ports)
    surround_cells = {(x, y, k) for x, y, _ in ring for k in (-3, -2, -1, 1, 2, 3)}
    material = ports["door_state"]
    rest = blockmap(trace["initial"])
    grid = rest.copy()
    actual = tuple(ports["lever"])
    counted = {tuple(b[:3]) for b in primary["blocks"]}
    device = tuple(primary["lever"])
    supplied = blockmap(timed["blocks"])
    cap = supplied[device] == "minecraft:stone"
    contact = (actual[0], actual[1], -1)
    via = supplied.get(contact, "").startswith("minecraft:repeater[")
    if cap:
        require(contact == (3, 8, -1) and actual[2] == (-2 if via else -1), "wrong input face")
    repeater = contact if via else None
    instrument = set(supplied) - counted - surround_cells
    clicks = [s["tick"] for s in timed["stimuli"]]
    require(len(clicks) == 6 and clicks[0] == 1 and clicks == sorted(set(clicks))
            and all(0 < b-a <= 400 for a, b in zip(clicks, clicks[1:]+[trace["ticks"]+1])),
            "missing or out-of-window clicks")
    seen = set(rest)
    changes = [[] for _ in range(trace["ticks"]+1)]
    for e in trace["entries"]:
        if e["kind"] == "set":
            changes[e["tick"]].append((tuple(e["pos"]), e["state"], e["phase"]))
    intact = all(grid.get(p) == WALL for p in surround_cells)
    floor = 0
    probe = trace.get("probe")
    if probe:
        require(len(probe["walkable"]) == len(probe["each"]) == trace["ticks"]+1, "missing sample")
    air_agreement = True
    events = []
    occlusion = []

    def view(opened):
        # A non-grazing straight ray departing a passage cell crosses a face.
        # Check the first solid layer at each face, never counting diagonal contacts.
        sides = []
        for sign in (-1, 1):
            clear = all(p not in grid for p in rays if p[2]*sign > 0)
            walls = all(grid.get(p) == WALL for p in surround_cells if p[2]*sign > 0)
            face = all(grid.get(p) == material for p in aperture)
            framed = all(grid.get(p) == material for p in ring) and aperture.isdisjoint(grid)
            sides.append(clear and walls and (framed if opened else face))
        occlusion.append(sides)

    view(False)
    for i, (start, stop) in enumerate(zip(clicks, clicks[1:]+[trace["ticks"]+1])):
        opening = i % 2 == 0
        target = "powered=" + ("false" if opening else "true")
        changed_at = []
        output = None
        clear = False
        toggled = False
        for tick in range(start, stop):
            age = tick-start+1
            for p, state, phase in changes[tick]:
                if p in surround_cells:
                    intact = False
                if p == actual and phase == "input" and tick == start and target in state:
                    toggled = True
                if p == repeater and target in state and output is None:
                    output = age
                if state == c.AIR:
                    grid.pop(p, None)
                else:
                    seen.add(p)
                    grid[p] = state
            air = (aperture | rays).isdisjoint(grid)
            if probe:
                air_agreement &= air == probe["walkable"][tick]
            if opening:
                good = probe["walkable"][tick] if probe else air
            else:
                good = all(grid.get(p) == material for p in aperture)
            if good != clear:
                changed_at.append(age)
                clear = good
        if opening:
            floor += sum(grid.get((x, 2, 0)) == material for x in range(2, 5))
        view(opening)
        reached = changed_at[-1] if clear else None
        input_age = output if via else 1
        normalized = reached+1-input_age if reached and input_age else None
        events.append(dict(opening=opening, duration=stop-start, transitions=changed_at,
                           from_use=reached, from_output=normalized, output_tick=output,
                           toggle=toggled and target in grid.get(actual, ""), endpoint=clear,
                           frame=sum(grid.get(p) == material for p in ring),
                           reset=None if opening else grid == rest))
    mechanism = seen - instrument - surround_cells
    stationary = all(grid.get(p) == WALL for p in surround_cells)
    actual_input = set(instrument)
    if via:
        actual_input.update((x, y-1, z) for x, y, z in (actual, repeater))
    base = set(blockmap(primary["blocks"]))
    checks = dict(initial=rest == blockmap(timed["blocks"]), unmodified_wall=intact and stationary,
                  within_bounds=all(0 <= x < primary["size"][0] and 0 <= y < 9 and z == 0
                                    for x, y, z in mechanism),
                  visibility=all(all(sides) for sides in occlusion),
                  inputs=all(e["toggle"] and (not via or e["output_tick"]) for e in events),
                  functional=all(e["endpoint"] for e in events),
                  reset=all(e["reset"] for e in events[1::2]))
    counted_box = mechanism if cap else mechanism-{device}
    with_device = mechanism | {contact} if cap else mechanism
    return dict(checks=checks, edges=events, face_visibility=occlusion,
                resting_occupied=len(base)+int(cap), external_cells=len(surround_cells),
                counted_baseline=c.dims(counted_box), device_included=c.dims(with_device),
                input_rig_included=c.dims(mechanism | actual_input), full_test=c.dims(seen),
                occupied_with_shell=len(rest), floor_matches=floor,
                native_agreement=air_agreement if probe else None)


def compare(run, pair, free, primary):
    label, fixture, ports, _ = pair
    key = fixture["id"]
    file = key + ".json"
    timed = read(run / "timed" / file)
    real = read(run / "vanilla" / file)
    sim = read(run / "engine" / file)
    probe_data = real["probe"]
    metrics = measure(real, timed, ports, primary)
    checks = dict(no_static_issue=not probe_data["static_issues"], entity_free=not any(probe_data["each"]),
                  native_air_agrees=metrics["native_agreement"], **metrics["checks"])
    row = dict(label=label, origin=real["origin"], match=False, java=metrics,
               checks=checks, event_count=len(real["entries"]), setup_gt=probe_data["settle"],
               piston_samples=sum(map(len,probe_data["powers"])),
               vanilla_sha256=digest(run / "vanilla" / file),
               fixture_sha256=digest(run / "fixtures" / file),
               engine_sha256=digest(run / "engine" / file))
    if key.startswith("hall"):
        row["air_comparison"] = dict(
            first_event=c.first_difference(free["entries"], real["entries"]),
            first_powers=c.first_difference(free["probe"]["powers"], probe_data["powers"]),
            first_collision=c.first_difference(free["probe"]["walkable"], probe_data["walkable"]),
            first_state=c.first_difference(sorted(free["initial"]),
                                          sorted(b for b in real["initial"] if not b[2])))
    if "unsupported" in sim:
        row["unsupported"] = sim["unsupported"]
        return row
    require(all(real[k] == sim[k] for k in ("fixture", "origin", "ticks")), "fixture mismatch")
    prediction = measure(sim, timed, ports, primary)
    row["engine"] = prediction
    pairs = dict(initial=(sorted(real["initial"]),sorted(sim["initial"])),
                 entries=(real["entries"],sim["entries"]), powers=(probe_data["powers"],sim["powers"]))
    row["differences"] = {k:c.first_difference(a,b) for k,(a,b) in pairs.items() if a != b}
    row["match"] = not row["differences"] and all(metrics[k] == prediction[k]
                                                 for k in metrics if k != "native_agreement")
    return row


def analyze(run, cases):
    rows = {}
    summary = {}
    with ZipFile(ARCHIVE) as z:
        for key, pair in cases.items():
            label, fixture, ports, _ = pair
            original = "ctrl" + key[key.index(label):]
            primary = read(run / "base" / (original+".json"))
            free = baseline(z, original, fixture["origin"]) if key.startswith("hall") else None
            if not (run / "vanilla" / (key+".json")).exists():
                rows[key] = dict(match=False, untested="missing capture")
                continue
            row = compare(run, pair, free, primary)
            rows[key] = row
            group = key.split("_")[0]
            s = summary.setdefault(group, dict(positions=0, passes=0, paired=0, events=0,
                                                air_differences=0, piston_samples=0, timing=[]))
            s["positions"] += 1
            s["passes"] += int(all(row["checks"].values()))
            s["paired"] += int(row["match"])
            s["events"] += row["event_count"]
            s["piston_samples"] += row["piston_samples"]
            s["air_differences"] += int(any(row.get("air_comparison", {}).values()))
            edges = row["java"]["edges"]
            worst = [max((e[k] or -1) for e in edges[i::2])
                     for k in ("from_use","from_output") for i in (0,1)]
            if worst not in s["timing"]:
                s["timing"].append(worst)
    return dict(summary=summary, results=rows, source_air_sha256=digest(ARCHIVE),
                probe_sha256=sha256(probe().encode()).hexdigest(), server_sha256=c.vanilla.DIGEST,
                driver_sha256=c.DRIVER, minecraft="26.3")


VARIANTS = ("hall", "quartz", "rep", "quartzrep")
CAP_VARIANTS = ("cap", "quartzcap", "caprep", "quartzcaprep")


def diagnostics(run, report):
    """Preserve the earliest measured difference, including failed initialization."""
    for group, summary in report["summary"].items():
        if not group.startswith("hall"):
            summary["air_differences"] = None
        summary["setup"] = []
    for key, row in report["results"].items():
        if "untested" in row:
            continue
        group = key.split("_")[0]
        f = read(run / "fixtures" / (key+".json"))
        data = (run / "vanilla" / (key+".json")).read_bytes()
        meta = json.loads(data.split(b',"entries":', 1)[0]+b"}")
        expected, rest = blockmap(f["blocks"]), blockmap(meta["initial"])
        panel = {(x,y,0) for x in (2,3,4) for y in (3,4,5)}
        mismatch = sorted(p for p in expected.keys() | rest.keys() if expected.get(p) != rest.get(p))
        masks = [p for p in meta["probe"]["powers"][0] if p[1] == 7 and 2 <= p[0] <= 4]
        values = dict(settle=row["setup_gt"], altered=len(mismatch), upper_pistons=masks,
                      closed=sum(expected[p] == rest.get(p) for p in panel))
        row["setup"] = values
        history = report["summary"][group]["setup"]
        if values not in history:
            history.append(values)
        if mismatch:
            row["setup_changes"] = [[*p, expected.get(p,c.AIR), rest.get(p,c.AIR)] for p in mismatch]
    return report


def regression(report, count):
    rows = report["results"]
    for name, row in rows.items():
        require(row["match"], f"{name} incomplete or divergent")
        failures = {k for k,v in row["checks"].items() if not v}
        if name.startswith(("rep56_", "quartzrep56_")):
            require(failures == {"functional", "initial", "visibility"} and row["setup"]["closed"] == 1,
                    f"unexpected negative control {name}")
        else:
            require(not failures, f"{name}: {failures}")
    for group, record in report["summary"].items():
        require(record["positions"] == count and record["paired"] == count, f"incomplete {group}")
        if group.startswith("hall"):
            require(record["air_differences"] == 0, f"air disagreement {group}")


def pack(run, path, report):
    """Share identical relative bodies without dropping any individual capture hash."""
    shared, mapping = {}, {}
    with ZipFile(path, "x", compression=ZIP_DEFLATED) as out:
        out.write(run / "results.json", "results.json")
        keep = ("agent patched:", "Minecraft ", "captured ", "entries by ")
        lines = (run / "capture.log").read_text().splitlines()
        out.writestr("capture-summary.txt", "\n".join(s for s in lines if s.startswith(keep))+"\n")
        for key, row in report["results"].items():
            if "untested" in row:
                continue
            name = f"vanilla/{key}.json"
            raw = (run / name).read_bytes()
            identity = c.compact(dict(fixture=key, origin=row["origin"]))[1:-2]
            require(raw.count(identity) == 1 and sha256(raw).hexdigest() == row["vanilla_sha256"],
                    "inconsistent trace identity or hash")
            signature = sha256(raw.replace(identity, b"", 1)).hexdigest()
            if signature not in shared:
                require(c.compact(json.loads(raw)) == raw, "lossy restoration")
                out.writestr(name, raw)
                shared[signature] = key
            mapping[key] = shared[signature]
            if not row["match"]:
                out.write(run / "engine" / (key+".json"), "engine/"+key+".json")
        out.writestr("representatives.json", c.compact(mapping))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new output directory")
    parser.add_argument("--replay", type=Path, help="restore archived Java observations")
    parser.add_argument("--archive", type=Path, help="write a compact capture package")
    parser.add_argument("--engine", type=Path, default=ROOT / "target/release/examples/control_trace")
    parser.add_argument("--limit", type=int, default=32, choices=range(1, 33))
    parser.add_argument("--variants", nargs="+", choices=VARIANTS + CAP_VARIANTS, default=VARIANTS)
    args = parser.parse_args()
    run = args.directory.resolve()
    require(not run.exists(), "select a new destination")
    require(not args.archive or not args.archive.exists(), "archive already exists")
    require(args.engine.is_file(), "expected prebuilt control_trace")
    cases = prepare(run, args.limit, args.variants)
    expected = None
    code = 0
    if args.replay:
        expected = c.restore(args.replay, run, cases)
    else:
        code = c.capture(run, probe())
    c.timed(run, run / "timed")
    subprocess.run([args.engine.resolve(), run / "timed", run / "engine"], check=True)
    report = diagnostics(run, analyze(run, cases))
    dump(run / "results.json", report)
    print(json.dumps(report["summary"], indent=2))
    if args.archive:
        pack(run, args.archive, report)
    require(expected is None or expected == report, "replay differed from stored results")
    require(not code, "failed server capture")
    regression(report, args.limit)


if __name__ == "__main__":
    main()
