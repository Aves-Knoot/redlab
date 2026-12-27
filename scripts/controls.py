"""Run imported Redstonepedia 3×3 controls on Java 26.3 and compare ordered Rust traces."""
import argparse
import json
import os
import subprocess
import sys
from hashlib import sha256
from itertools import zip_longest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import vanilla
from reload import DRIVER, digest, dump, read, require

ROOT = vanilla.ROOT
HERE = Path(__file__).resolve().parent
STAGES = ["state", "phase", "order"]
sys.path.insert(0, str(ROOT / "records"))
from redstonepedia.convert import convert


def prepare(inputs, out, limit):
    require(digest(inputs / "manifest.json") ==
            "6a88474ed7ebd37023f3d504cabe3b4e10be008aeec9157f4dda8e573829300d", "Unreviewed sources")
    require(digest(inputs / "offsets.json") ==
            "35012688e5f181c7a6e0d37a28dd161505459faaac0ffb48366e2d9290b00920", "Offsets changed")
    manifest = read(inputs / "manifest.json")
    offsets = read(inputs / "offsets.json")
    require(len(set(map(tuple, offsets))) == 32, "Expected 32 distinct positions")
    out.mkdir(parents=True)
    cases = {}
    for label in ("56", "63"):
        src = inputs / label
        record = manifest["designs"][label]
        require(digest(src / "source.txt") == record["sha256"], "Original input hash mismatch")
        layout = read(src / "layout.json")
        ports = read(src / "ports.json")
        require(convert((src / "source.txt").read_text()) == dict(layout=layout, ports=ports),
                "Normalized layout or ports differ from original")
        blocks = sorted([x, y, z, layout["palette"][c]]
                        for y, layer in enumerate(layout["layers"])
                        for z, row in enumerate(layer) for x, c in enumerate(row) if c != ".")
        require(ports["door"] == [2, 3, 0] and ports["size"][1:] == [9, 1]
                and len(blocks) == ports["initial_occupied"], "Control geometry changed")
        for i, offset in enumerate(offsets[:limit]):
            origin = [a + b for a, b in zip(offset, ports["source_origin"])]
            name = f"ctrl{label}_{i:02}"
            key = name + "@r0"
            fixture = dict(format=1, id=key, name=name, transform="r0", levels=STAGES,
                           size=ports["size"], origin=origin, margin=5, ticks=2400,
                           blocks=blocks, stimuli=[], lever=ports["lever"])
            dump(out / (key + ".json"), fixture)
            cases[key] = (label, fixture, ports, record["reported"])
    return cases


def patched_driver(tmp, probe=None):
    agent, cp = vanilla.prepare(vanilla.CACHE)
    host = subprocess.check_output(["rustc", "-vV"], text=True).split("host: ")[1].split()[0]
    meta = json.loads(subprocess.check_output(
        ["cargo", "metadata", "--offline", "--locked", "--format-version", "1",
         "--filter-platform", host], cwd=ROOT))
    package = next(p for p in meta["packages"] if p["name"] == "tickwright-engine")
    src = Path(package["manifest_path"]).parents[2] / "harness/src/tickwright/harness/Capture.java"
    require(digest(src) == DRIVER, "Unreviewed Tickwright driver")
    text = src.read_text()
    patches = [
        ("parse(blocks, a.get(3).getAsString()), QUIET", "parse(blocks, a.get(3).getAsString()), RAW"),
        ("JsonArray initial = new JsonArray();",
         "ControlProbe probe = new ControlProbe(fixture, origin, min, max);\n"
         "        JsonArray initial = new JsonArray();"),
        ("for (JsonObject s : stimuli.getOrDefault(t, List.of())) {",
         "probe.input(t);\n                    for (JsonObject s : stimuli.getOrDefault(t, List.of())) {"),
        ("tick();\n                if (trackEntities) {",
         "tick();\n                if (probe.end(t)) { ticks = t; break; }\n                if (trackEntities) {"),
        ('trace.add("initial", initial);', 'trace.add("initial", initial); trace.add("probe", probe.details);'),
    ]
    for old, new in patches:
        require(text.count(old) == 1, f"Driver anchor mismatch: {old}")
        text = text.replace(old, new)
    source = tmp / "Capture.java"
    source.write_text(text.rstrip()[:-1] + (probe or (HERE / "ControlProbe.java.in").read_text()) + "}\n")
    subprocess.run(["javac", "-J-XX:ActiveProcessorCount=2", "-nowarn", "-cp", cp,
                    "-d", tmp, source], cwd=tmp, check=True)
    return agent, os.pathsep.join([str(tmp), cp])


def capture(run, probe=None):
    with TemporaryDirectory(dir=run) as scratch, (run / "capture.log").open("w") as log:
        tmp = Path(scratch)
        agent, cp = patched_driver(tmp, probe)
        result = subprocess.run(["java", "-Xmx1400m", "-XX:ActiveProcessorCount=2",
                                 "-XX:TieredStopAtLevel=1", "-Djava.awt.headless=true",
                                 f"-javaagent:{agent}", "-cp", cp, "tickwright.harness.Capture",
                                 "--fixtures", run / "fixtures", "--out", run / "vanilla",
                                 "--universe", tmp / "world"],
                                cwd=tmp, stdout=log, stderr=subprocess.STDOUT, timeout=1200)
        return result.returncode


def timed(run, output):
    """Use the exact observed Java inputs, even on a differing engine."""
    output.mkdir()
    for path in sorted((run / "vanilla").glob("*.json")):
        f = read(run / "fixtures" / path.name)
        trace = read(path)
        require(trace["fixture"] == f["id"] and trace["source"] == "vanilla"
                and trace["mc_version"] == "26.3" and trace["levels"] == STAGES
                and trace["origin"] == f["origin"], f"Wrong trace {path.name}")
        f["ticks"] = trace["ticks"]
        f["settle"] = trace["probe"]["settle"]
        f["stimuli"] = [dict(tick=t, action="use", pos=f["lever"])
                        for t in trace["probe"]["flips"]]
        del f["lever"]
        dump(output / path.name, f)


def geometry(ports):
    x, y, z = ports["door"]
    side = ports.get("side", 3)
    door = {(x+i, y+j, z) for i in range(side) for j in range(side)}
    rays = {(i, j, z+k) for i, j, _ in door for k in (-3, -2, -1, 1, 2, 3)}
    frame = {(i+dx, j+dy, z) for i, j, _ in door
             for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))} - door
    return door, rays, frame


AIR = "minecraft:air"


def dims(points):
    return [max(axis) - min(axis) + 1 for axis in zip(*points)]


def measure(trace, fixture, ports):
    """Score the trace itself. Only Java exposes native collision and survival checks."""
    door, rays, frame = geometry(ports)
    rest = {tuple(b[:3]): b[3] for b in trace["initial"]}
    lever = tuple(ports["lever"])
    material = ports["door_state"]
    probe = trace.get("probe")
    ticks = fixture["ticks"]
    clicks = [s["tick"] for s in fixture["stimuli"]]
    require(len(clicks) == 6 and clicks[0] == 1 and
            all(0 < b-a <= 400 for a, b in zip(clicks, clicks[1:] + [ticks+1])),
            "Invalid edge schedule")
    require(1 <= fixture["settle"] <= 400, "Invalid setup interval")
    require(material in {"minecraft:stone", "minecraft:oak_log[axis=y]", "minecraft:smooth_stone"}, "Unknown payload")
    if probe:
        require(len(probe["walkable"]) == ticks + 1 and len(probe["entities"]) == 7,
                "Incomplete GameTest observations")

    def frame_count(world):
        return sum(world.get(p) == material for p in frame)

    def closed(world):
        return all(world.get(p) == material for p in door)

    def on(world, expected):
        state = world.get(lever, "")
        return state.startswith("minecraft:lever[") and f"powered={str(expected).lower()}" in state

    writes = [[] for _ in range(ticks + 1)]
    lever_writes = []
    for e in trace["entries"]:
        if e["kind"] == "set":
            pos = tuple(e["pos"])
            writes[e["tick"]].append((pos, e["state"]))
            if pos == lever and e["phase"] == "input":
                lever_writes.append(e["tick"])

    setup_unchanged = sorted(trace["initial"]) == fixture["blocks"]
    # The archived classic6 wires have zero power despite the powered lever.
    # Require the exact reachable grid after settling, including the five wire levels.
    setup_ok = sorted(trace["initial"]) == ports.get("expected_rest", fixture["blocks"])
    base_checks = (setup_ok and closed(rest) and on(rest, True)
                   and rays.isdisjoint(rest) and lever_writes == clicks)
    swept = set(rest)
    world = rest.copy()
    seen = [rest]
    periodic = False
    edges = []
    all_air = True
    for i, (start, stop) in enumerate(zip(clicks, clicks[1:] + [ticks+1])):
        opening = i % 2 == 0
        transitions = []
        good = False
        for t in range(start, stop):
            for pos, state in writes[t]:
                if state == AIR:
                    world.pop(pos, None)
                else:
                    world[pos] = state
            swept.update(world)
            air = (door | rays).isdisjoint(world)
            if probe:
                all_air &= air == probe["walkable"][t]
            now = (probe["walkable"][t] if probe else air) if opening else closed(world)
            if now != good:
                transitions.append(t - start + 1)
                good = now
        endpoint = good and on(world, not opening) and rays.isdisjoint(world)
        edge = dict(opening=opening, duration=stop-start, endpoint=endpoint,
                    changes=transitions, bounce=len(transitions) > 1,
                    stable_gt=transitions[-1] if good else None, frame=frame_count(world))
        if opening:
            edge["exact_air"] = door.isdisjoint(world)
        else:
            edge["reset"] = world == rest
            periodic |= world in seen
            seen.append(world.copy())
        edges.append(edge)
    shape = dims(swept - {lever})
    placed = sum(not state.startswith("minecraft:piston_head[") for state in rest.values())
    mechanics = base_checks and periodic and all(edge["endpoint"] for edge in edges)
    exact = mechanics and all(edge["reset"] for edge in edges[1::2])
    return dict(initial_unchanged=setup_unchanged, occupied=len(rest), placed=placed,
                dimensions=shape, volume=shape[0]*shape[1]*shape[2], with_lever=dims(swept),
                rest_frame=frame_count(rest), edges=edges, periodic=periodic, exact_reset=exact,
                endpoints_ok=mechanics, axial_frame_checks=exact and all(
                    e["exact_air"] and e["frame"] == len(frame) for e in edges[::2]),
                no_open_bounce=not any(e["bounce"] for e in edges[::2]),
                native_air_equivalent=all_air if probe else None)


def first_difference(a, b):
    for k, (x, y) in enumerate(zip_longest(a, b, fillvalue="<missing>")):
        if x != y:
            return dict(index=k, vanilla=x, engine=y)
    return None


def compare(fixture, ports, java, engine, reported):
    metrics = measure(java, fixture, ports)
    probe = java["probe"]
    checks = dict(static_ok=not probe["static_issues"], entity_free_at_endpoints=not any(probe["entities"]),
                  exact_documented_reset=metrics["exact_reset"],
                  legal_pinned_dimensions=all(metrics[k] == reported[k] for k in ("dimensions", "volume", "placed")))
    row = dict(java=metrics, source_checks=checks, ticks=java["ticks"], setup_gt=probe["settle"],
               event_count=len(java["entries"]), observed_bases=sum(map(len, probe["powers"])))
    if "unsupported" in engine:
        return dict(row, unsupported=engine["unsupported"], match=False)
    require(all(java[k] == engine[k] for k in ("fixture", "origin", "ticks")), "Trace metadata mismatch")
    scores = measure(engine, fixture, ports)
    require(len(probe["powers"]) == java["ticks"] + 1, "Incomplete power observations")
    pairs = dict(initial=(sorted(java["initial"]), sorted(engine["initial"])),
                 entries=(java["entries"], engine["entries"]), powers=(probe["powers"], engine["powers"]))
    differences = {k: first_difference(a, b) for k, (a, b) in pairs.items() if a != b}
    if "ordinary_paste_no_input" in engine:
        sets = [e for e in engine["ordinary_paste_no_input"] if e["kind"] == "set"]
        row["ordinary_paste"] = dict(ticks_no_input=20, writes=len(sets), first=sets[:4])
    common = all(metrics[k] == scores[k] for k in scores if k != "native_air_equivalent")
    return dict(row, engine=scores, differences=differences, match=not differences and common)


def compact(value):
    return json.dumps(value, separators=(",", ":")).encode() + b"\n"


def analyze(run, cases, labels=("56", "63")):
    rows = {}
    for key, (label, expected, ports, reported) in cases.items():
        file = key + ".json"
        path = run / "vanilla" / file
        if not path.exists():
            rows[key] = dict(match=False, missing="vanilla")
            continue
        require(expected == read(run / "fixtures" / file), f"Unexpected source {file}")
        java = read(path)
        engine_path = run / "engine" / file
        engine = read(engine_path) if engine_path.exists() else {"unsupported": "missing engine"}
        row = compare(read(run / "timed" / file), ports, java, engine, reported)
        row.update(label=label, origin=java["origin"], vanilla_sha256=digest(path),
                   fixture_sha256=digest(run / "fixtures" / file),
                   engine_sha256=digest(engine_path) if engine_path.exists() else None,
                   order_sha256=sha256(compact(java["entries"])).hexdigest(),
                   power_sha256=sha256(compact(java["probe"]["powers"])).hexdigest())
        rows[key] = row
    summary = {}
    for label in labels:
        group = [v for v in rows.values() if v.get("label") == label]
        origin = f"ctrl{label}_00@r0"
        if "java" not in rows[origin]:
            summary[label] = dict(complete=False)
            continue
        reported = cases[origin][3]
        edges = rows[origin]["java"]["edges"]
        timing = [max((e["stable_gt"] or -1) for e in edges[i::2]) for i in (0, 1)]
        matches = sum(r["match"] for r in group)
        source = sum(all(r["source_checks"].values()) for r in group)
        timing_match = timing == [reported["opening_gt"], reported["closing_gt"]]
        summary[label] = dict(positions=len(group), source_checks=source, matching=matches,
                              complete=matches == source == 32 and timing_match,
                              origin_worst_stable_gt=timing, reported=reported,
                              unique_orders=len({r["order_sha256"] for r in group}),
                              unique_power_traces=len({r["power_sha256"] for r in group}),
                              event_count=sum(r["event_count"] for r in group),
                              observed_bases=sum(r["observed_bases"] for r in group),
                              axial_frame_checks=sum(r["java"]["axial_frame_checks"] for r in group))
    return dict(summary=summary, results=rows, minecraft="26.3", server_sha256=vanilla.DIGEST,
                capture_sha256=DRIVER, probe_sha256=digest(HERE / "ControlProbe.java.in"),
                classification="imported control, fixed orientation, raw setup")


def pack(run, dest, report):
    """Elide duplicate bodies. Retain every original hash and enforce byte-exact restoration."""
    shared = {}
    mapping = {}
    with ZipFile(dest, "x", compression=ZIP_DEFLATED) as out:
        out.write(run / "results.json", "results.json")
        keep = ("agent patched:", "Minecraft ", "captured ", "entries by ")
        log = (run / "capture.log").read_text().splitlines()
        out.writestr("capture-summary.txt", "\n".join(s for s in log if s.startswith(keep)) + "\n")
        for key, row in report["results"].items():
            path = run / "vanilla" / (key + ".json")
            if not path.exists():
                continue
            data = read(path)
            require(sha256(compact(data)).hexdigest() == row["vanilla_sha256"],
                    f"Lossless JSON round-trip failed {key}")
            data.pop("origin")
            data.pop("fixture")
            signature = sha256(compact(data)).hexdigest()
            if signature not in shared:
                shared[signature] = key
                out.write(path, f"vanilla/{key}.json")
            mapping[key] = shared[signature]
            if not row["match"] and row["engine_sha256"]:
                out.write(run / "engine" / path.name, f"engine/{key}.json")
        out.writestr("representatives.json", compact(mapping))


def restore(archive, run, cases):
    out = run / "vanilla"
    out.mkdir()
    with ZipFile(archive) as source:
        report = json.loads(source.read("results.json"))
        mapping = json.loads(source.read("representatives.json"))
        require(set(mapping) == set(cases), "Position set changed or incomplete evidence")
        (run / "capture.log").write_bytes(source.read("capture-summary.txt"))
        for key, (_, fixture, _, _) in cases.items():
            require(mapping[key] in cases, "Unknown representative")
            row = report["results"][key]
            require(digest(run / "fixtures" / (key + ".json")) == row["fixture_sha256"],
                    f"Inputs differ for {key}")
            data = json.loads(source.read(f"vanilla/{mapping[key]}.json"))
            data.update(fixture=key, origin=fixture["origin"])
            encoded = compact(data)
            require(sha256(encoded).hexdigest() == row["vanilla_sha256"], f"Bad trace {key}")
            (out / (key + ".json")).write_bytes(encoded)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="fresh output directory")
    parser.add_argument("--inputs", type=Path, default=ROOT / "records/redstonepedia")
    parser.add_argument("--engine", type=Path, help="prebuilt control_trace example")
    parser.add_argument("--replay", type=Path, help="use archived Java observations")
    parser.add_argument("--archive", type=Path, help="write compact evidence zip")
    args = parser.parse_args()
    run = args.run.resolve()
    require(not run.exists(), f"Expected a fresh run directory: {run}")
    cases = prepare(args.inputs, run / "fixtures", 32)
    previous = None
    status = 0
    if args.replay:
        previous = restore(args.replay, run, cases)
    else:
        status = capture(run)
    timed(run, run / "timed")
    cmd = ([args.engine.resolve()] if args.engine else
           ["cargo", "run", "--release", "--locked", "-j1", "--example", "control_trace", "--"])
    subprocess.run([*cmd, run / "timed", run / "engine"], cwd=ROOT, check=True)
    report = analyze(run, cases)
    dump(run / "results.json", report)
    if args.archive:
        pack(run, args.archive, report)
    print(json.dumps(report["summary"], indent=2))
    require(status == 0, f"Java capture failed, inspect {run / 'capture.log'}")
    require(all(r["complete"] for r in report["summary"].values()), "Incomplete or differing controls")
    if previous:
        require(previous == report, "Replay differs, compare results.json")


if __name__ == "__main__":
    main()
