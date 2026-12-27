"""Exercise raw 3×3 controls and derivatives under fixed, transformed lever schedules."""
import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

import controls as c
from check_bounds import violations
from reload import digest, dump, read, require

TRANSFORMS = [m + "r" + str(90 * i) for m in ("", "m") for i in range(4)]
ORIGINS = [[0, 100, 0], [15, 100, -1]]
INTERVALS = [42, 59]
SIDES = ["north", "east", "south", "west"]
PALETTE = set("""
dropper iron_trapdoor lever note_block oak_log observer piston piston_head redstone_lamp
redstone_wire repeater smooth_stone sticky_piston stone redstone_torch redstone_wall_torch
redstone_block comparator glass target
""".split())


def turn(transform):
    return int(transform.split("r")[1]) // 90


def pos(xyz, size, transform):
    x, y, z = xyz
    w, _, d = size
    if transform.startswith("m"):
        x = w - 1 - x
    for _ in range(turn(transform)):
        x, z, w, d = d - 1 - z, x, d, w
    return [x, y, z]


def state(text, transform):
    """Transform only the declared palette, including wire shape keys."""
    def direction(name):
        if name not in SIDES:
            return name
        i = SIDES.index(name)
        if transform.startswith("m"):
            i = -i
        return SIDES[(i + turn(transform)) % 4]

    block, sep, properties = text.partition("[")
    require(block.startswith("minecraft:") and block[10:] in PALETTE,
            f"Unreviewed state transform {block}")
    if not sep:
        return block
    fields = []
    require(properties.endswith("]"), "Malformed block state")
    for prop in properties[:-1].split(","):
        k, v = prop.split("=")
        if k == "facing":
            v = direction(v)
        if k == "axis" and turn(transform) % 2:
            v = {"x": "z", "z": "x"}.get(v, v)
        fields.append(f"{direction(k)}={v}")
    return block + "[" + ",".join(sorted(fields)) + "]"


def sources(candidate, door):
    if candidate is None:
        with TemporaryDirectory() as t:
            import_cases = c.prepare(c.ROOT / "records/redstonepedia", Path(t) / "inputs", 1)
        return {"rp" + label: (fixture, ports, reported)
                for label, fixture, ports, reported in import_cases.values()}

    src = read(candidate)
    require(set(src) <= {"blocks", "size", "lever", "door"}, "Unexpected candidate fields")
    blocks = src["blocks"]
    size = src["size"]
    require(len(size) == 3 and all(type(n) is int and 1 <= n <= 32 for n in size), "Bad size")
    require(len(blocks) <= 1024, "Unexpected candidate size")
    world = {tuple(b[:3]): b[3] for b in blocks}
    require(len(world) == len(blocks) and all(
        len(p) == 3 and all(type(x) is int and 0 <= x < n for x, n in zip(p, size)) for p in world),
        "Duplicate or out-of-range coordinates")
    lever = tuple(src["lever"])
    require([p for p, s in world.items() if s.startswith("minecraft:lever[")] == [lever]
            and "powered=true" in world[lever], "Need one powered lever")
    require(door is None or "door" not in src, "Two door coordinates")
    corner = src.get("door", door)
    require(corner and len(corner) == 3 and all(type(x) is int for x in corner), "Missing door")
    require(tuple(corner) in world, "Missing door material at corner")
    ports = dict(door=corner, lever=list(lever), door_state=world[tuple(corner)])
    require(ports["door_state"] in {"minecraft:stone", "minecraft:oak_log[axis=y]",
                                   "minecraft:smooth_stone"}, "Unsupported panel material")
    panels, rays, _ = c.geometry(ports)
    require(all(world.get(p) == ports["door_state"] for p in panels) and rays.isdisjoint(world),
            "Partial panels or blocked approaches")
    dims = c.dims(set(world) - {lever})
    declared = dict(dimensions=dims, volume=dims[0] * dims[1] * dims[2],
                    placed=sum(not s.startswith("minecraft:piston_head[") for s in world.values()))
    return {"derived": (src, ports, declared)}


def prepare(out, candidate=None, door=None):
    out.mkdir(parents=True)
    cases = {}
    for label, (base, ports, expected) in sources(candidate, door).items():
        panels, rays, _ = c.geometry(ports)
        for transform in TRANSFORMS:
            shape = base["size"]
            swapped = turn(transform) % 2 == 1
            block_list = sorted([*pos(b[:3], shape, transform), state(b[3], transform)]
                                for b in base["blocks"])
            passage = [pos(p, shape, transform) for p in panels | rays]
            door_min = list(map(min, zip(*(pos(p, shape, transform) for p in panels))))
            lever = pos(ports["lever"], shape, transform)
            # The scorer uses the X-Y plane. Swap X and Z for perpendicular planes.
            scoring = dict(door=door_min[::-1] if swapped else door_min,
                           door_state=ports["door_state"], lever=lever[::-1] if swapped else lever)
            for i, origin in enumerate(ORIGINS):
                for hold in INTERVALS:
                    name = f"{label}_p{i}_h{hold}"
                    key = name + "@" + transform
                    fixture = dict(format=1, id=key, name=name, transform=transform, levels=c.STAGES,
                                   size=shape[::-1] if swapped else shape, origin=origin, margin=5,
                                   blocks=block_list, stimuli=[], ticks=hold*6, lever=lever, hold=hold,
                                   low=list(map(min, zip(*passage))), high=list(map(max, zip(*passage))))
                    dump(out / (key + ".json"), fixture)
                    cases[key] = (label, fixture, scoring, expected)
    return cases


def probe():
    java = (c.HERE / "ControlProbe.java.in").read_text()
    for old, new in [
        ("final int width;", """final int width, height, depth, hold;
    final BlockPos low, high;
    final JsonArray idleEdges = new JsonArray();
    int peak = 0;"""),
        ("this.box = ", """this.height = fixture.getAsJsonArray("size").get(1).getAsInt();
        this.depth = fixture.getAsJsonArray("size").get(2).getAsInt();
        this.hold = fixture.get("hold").getAsInt();
        low = origin.offset(pos(fixture.getAsJsonArray("low")));
        high = origin.offset(pos(fixture.getAsJsonArray("high")));
        details.add("idle_edges",idleEdges);
        this.box = """),
        ("origin.offset(width+1,10,2)", "origin.offset(width+1,height+1,depth+1)"),
        ("origin.offset(2,3,-3),origin.offset(4,5,3)", "low,high"),
        ("for (int y=0; y<9; y++) {", "for (int y=0; y<height; y++) for(int z=0; z<depth; z++) {"),
        ("origin.offset(x,y,0)", "origin.offset(x,y,z)"),
        ("row.add(y); row.add(0);", "row.add(y); row.add(z);"),
        ("if (last == t-1)", "if ((t-1) % hold == 0)"),
        ("""if (t-last > 400) throw new IllegalStateException("edge did not settle");
        if (!idle()) return false;
        last = t;""", """peak = Math.max(peak,level.getEntitiesOfClass(Entity.class,box).size());
        details.addProperty("peak_entities",peak);
        if (t % hold != 0) return false;
        idleEdges.add(idle());""")
    ]:
        require(java.count(old) == 1, f"Unknown Java probe anchor {old}")
        java = java.replace(old, new)
    return java


def project(fixture, trace):
    """Map the two vertical aperture planes to the scorer's X-Y plane."""
    if turn(fixture["transform"]) % 2 == 0 or "unsupported" in trace:
        return fixture, trace

    def blocks(rows):
        return sorted([z, y, x, s] for x, y, z, s in rows)

    events = [dict(e, pos=e["pos"][::-1]) if e["kind"] == "set" else e
              for e in trace["entries"]]
    return (dict(fixture, blocks=blocks(fixture["blocks"])),
            dict(trace, entries=events, initial=blocks(trace["initial"])))


def broadcasts(fixture, trace):
    """Check power updates at the attachment and one cell beyond in every orientation."""
    lever = tuple(fixture["lever"])
    grid = {tuple(b[:3]): b[3] for b in trace["initial"]}
    if not grid.get(lever, "").startswith("minecraft:lever["):
        return False
    props = dict(s.split("=") for s in grid[lever].split("[")[1][:-1].split(","))
    side = props["facing"] if props["face"] == "wall" else props["face"]
    delta = {"floor": (0, -1, 0), "ceiling": (0, 1, 0), "north": (0, 0, 1),
             "south": (0, 0, -1), "east": (-1, 0, 0), "west": (1, 0, 0)}[side]
    support, beyond = [tuple(a + j*b for a, b in zip(lever, delta)) for j in (1, 2)]
    if support not in grid:
        return False
    seen = {}
    for e in trace["entries"]:
        if e["phase"] != "input":
            continue
        tick, point = e["tick"], tuple(e["pos"])
        if e["kind"] == "set" and point == lever:
            seen[tick] = set()
        if e["kind"] == "neighbor" and tick in seen:
            seen[tick].add(point)
    return len(seen) == 6 and all({support, beyond} <= points for points in seen.values())


def analyze(run, cases):
    results = {}
    for key, (label, fixture, ports, expected) in cases.items():
        name = key + ".json"
        path = run / "vanilla" / name
        if not path.is_file():
            results[key] = dict(label=label, match=False, passed=False, missing="vanilla")
            continue
        require(fixture == read(run / "fixtures" / name), f"Fixture changed {key}")
        timed = read(run / "timed" / name)
        java = read(path)
        engine_path = run / "engine" / name
        engine = read(engine_path) if engine_path.exists() else {"unsupported": "missing engine"}
        f, a = project(timed, java)
        _, b = project(timed, engine)
        row = c.compare(f, ports, a, b, expected)
        if "unsupported" not in engine:
            require(row["match"] is False or java["entries"] == engine["entries"],
                    "Raw ordering mismatch lost during projection")
        details = java["probe"]
        stable = [[e["stable_gt"] for e in row["java"]["edges"][i::2]] for i in (0, 1)]
        hold = fixture["hold"]
        bad_write = next(violations(java, fixture["size"], None), None)
        checks = dict(
            fixed_clicks=(java["ticks"] == 6*hold and
                          details["flips"] == [1 + hold*i for i in range(6)]),
            idle=details["idle_edges"] == [True]*6,
            bounds=bad_write is None,
            no_observed_entities=details["peak_entities"] == 0,
            lever_broadcasts=broadcasts(fixture, java),
            exact_air=row["java"]["native_air_equivalent"],
            open_frame=row["java"]["axial_frame_checks"],
        )
        if "opening_gt" in expected:
            checks["reference_timing"] = stable == [[expected["opening_gt"]]*3,
                                                   [expected["closing_gt"]]*3]
        row.update(label=label, origin=fixture["origin"], hold=hold, transform=fixture["transform"],
                   checks=checks, first_out_of_bounds=bad_write, vanilla_sha256=digest(path),
                   writes=sum(e["kind"] == "set" for e in java["entries"]),
                   engine_sha256=digest(engine_path) if engine_path.is_file() else None,
                   fixture_sha256=digest(run / "fixtures" / name),
                   passed=row["match"] and all(checks.values()) and all(row["source_checks"].values()))
        results[key] = row

    summary = {}
    for label in sorted({label for label, *_ in cases.values()}):
        group = {k: v for k, v in results.items() if v["label"] == label}
        complete = [r for r in group.values() if "java" in r]
        edges = [e for row in complete for e in row["java"]["edges"]]
        times = [[e["stable_gt"] for e in edges[i::2] if e["stable_gt"]] for i in (0, 1)]
        summary[label] = dict(captures=len(complete), passed=sum(r["passed"] for r in complete),
                              failures=[k for k, r in group.items() if not r["passed"]],
                              stable_gt=[sorted(set(samples)) for samples in times],
                              cycles=len(edges)//2, opening_bounces=sum(e["bounce"] for e in edges[::2]),
                              ordered_matches=sum(r["match"] for r in complete),
                              events=sum(r["event_count"] for r in complete),
                              powers=sum(r["observed_bases"] for r in complete),
                              writes=sum(r["writes"] for r in complete),
                              ticks=sum(r["ticks"] for r in complete))
    return dict(summary=summary, results=results, minecraft="26.3",
                server_sha256=c.vanilla.DIGEST, capture_sha256=c.DRIVER,
                probe_sha256=sha256(probe().encode()).hexdigest(),
                origins=ORIGINS, holds=INTERVALS, transforms=TRANSFORMS,
                classification="raw initialized imported control or derivative")


def archive(run, dest, report, cases):
    # Preserve representative fixture files for the project-wide write bounds audit.
    c.pack(run, dest, report)
    with ZipFile(dest, "a", compression=ZIP_DEFLATED) as out:
        for key in cases:
            name = "fixtures/" + key + ".json"
            out.write(run / name, name)


def finish(run, engine, cases, destination=None, previous=None):
    c.timed(run, run / "timed")
    cmd = ([engine.resolve()] if engine else
           ["cargo", "run", "--locked", "--release", "-j1", "--example", "control_trace", "--"])
    subprocess.run([*cmd, run / "timed", run / "engine"], cwd=c.ROOT, check=True)
    report = analyze(run, cases)
    dump(run / "results.json", report)
    print(json.dumps(report["summary"], indent=2), flush=True)
    if destination:
        archive(run, destination, report, cases)
    if previous:
        require(previous == report, "The replay differs, inspect results.json")
    require(all(r["passed"] == 32 for r in report["summary"].values()), "Incomplete or differing cases")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--engine", type=Path, help="prebuilt control_trace executable")
    parser.add_argument("--candidate", type=Path, help="one closed powered derivative input")
    parser.add_argument("--door", type=int, nargs=3, help="aperture corner if absent from candidate")
    args = parser.parse_args()
    run = args.run.resolve()
    require(not run.exists(), "Use a fresh output directory")
    require(args.candidate or args.door is None, "Only derivatives can override the door")
    cases = prepare(run / "fixtures", args.candidate, args.door)
    if args.replay:
        with ZipFile(args.replay) as z:
            for key in cases:
                name = "fixtures/" + key + ".json"
                require(z.read(name) == (run / name).read_bytes(), f"Unexpected fixture {key}")
        previous = c.restore(args.replay, run, cases)
    else:
        previous = None
        require(c.capture(run, probe()) == 0, f"Review {run / 'capture.log'}")
    finish(run, args.engine, cases, args.archive, previous)


if __name__ == "__main__":
    main()
