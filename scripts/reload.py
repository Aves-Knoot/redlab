"""Check settled, persisted builds in three separate Java 26.3 GameTest processes."""
import argparse
import json
import os
import re
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import vanilla

ROOT = vanilla.ROOT
DRIVER = "fffac252a37726a98f73c56994a8526b1ffbb432ac02affb98840a578d857b00"
CASES = {"extender": 0, "door-2x2": 1}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def dump(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def driver(tmp):
    """Adapt only the pinned MIT Tickwright driver, leaving the game and agent untouched."""
    agent, cp = vanilla.prepare(vanilla.CACHE)
    meta = subprocess.check_output(
        ["cargo", "metadata", "--offline", "--locked", "--format-version", "1",
         "--filter-platform", subprocess.check_output(["rustc", "-vV"], text=True).split("host: ")[1].split()[0]],
        cwd=ROOT)
    engine = next(p for p in json.loads(meta)["packages"] if p["name"] == "tickwright-engine")
    src = Path(engine["manifest_path"]).parents[2] / "harness/src/tickwright/harness/Capture.java"
    source = src.read_text()
    require(sha256(source.encode()).hexdigest() == DRIVER, "Unexpected Tickwright source")
    # Preserve loaded chunks between cases. These tests use disjoint boxes in a new world.
    source = source.replace("deleteRecursively(universe);", "").replace("clear(min, max);", "")
    source = source.replace("server.halt(false);", """
        if (!server.saveEverything(false, true, true)) {
            throw new IllegalStateException("world save failed");
        }
        server.close();
        System.out.println("Redlab flushed and closed the server");
    """)
    java = tmp / "Capture.java"
    java.write_text(source)
    subprocess.run(["javac", "-J-XX:ActiveProcessorCount=2", "-nowarn", "-cp", cp, "-d", tmp, java],
                   check=True, cwd=tmp)
    return agent, os.pathsep.join([str(tmp), cp])


SOURCES = {}


def source(name):
    return SOURCES.get(name, ROOT / "discoveries" / name)


def protocols(name):
    if name == "relay":
        return ("interval-60.json", "interval-72.json")
    if name == "three":
        return ("interval-20.json", "interval-28.json")
    if name in ("paired-2x3","candidate"):
        return ("interval-8.json", "interval-12.json")
    return ("protocol.json",)


def validate_stacks(fixture, protocol, imported, name="three"):
    """Audit the generated item plan without permitting direct block writes or arbitrary cleanup."""
    warmup = protocol["warmup"]
    intervals, cycles = ((60, 72), 4) if name == "relay" else ((20, 28), 12)
    require(protocol.get("scaffold") and protocol["interval"] in intervals
            and protocol["cycles"] == cycles and len(protocol["inputs"]) == 1,
            "Expected scaffold construction and one lever at the specified cadence")
    width, height, depth = fixture["size"]
    floor = {(x, 0, z) for x in range(width) for z in range(depth)}
    require(sorted(fixture["blocks"]) == sorted([*p, "minecraft:stone"] for p in floor),
            "Unexpected preplaced components")
    target = {(x, y+1, z): imported["palette"][symbol]
              for y, layer in enumerate(imported["layers"]) for z, row in enumerate(layer)
              for x, symbol in enumerate(row) if symbol != "."}
    placed = set(floor)
    temporary = []
    removed = []
    adjustments = {}
    directions = {"up": (0, 1, 0), "east": (1, 0, 0), "west": (-1, 0, 0)}
    clicks = []
    for i, action in enumerate(fixture["stimuli"], 1):
        p = tuple(action["pos"])
        if action["tick"] > warmup:
            clicks.append(action)
            continue
        require(not clicks and action["tick"] == i, "Invalid build order")
        if action["action"] == "place":
            require(not removed and action["face"] in directions and p in placed,
                    "Placement lacks a support")
            at = tuple(a+b for a, b in zip(p, directions[action["face"]]))
            require(at not in placed and all(0 <= x < n for x, n in zip(at, (width, height, depth))),
                    "Duplicate or out-of-bounds placement")
            placed.add(at)
            item = action["item"]
            if at not in target:
                require(item == "stone" and action["face"] == "up", "Unknown temporary item")
                temporary.append(at)
                continue
            block, props = parts(target[at])
            require(item == ("redstone" if block == "redstone_wire" else block),
                    "Placement differs from schematic")
            if block == "repeater":
                delay = next(int(s[6:]) for s in props if s.startswith("delay="))
                require(1 <= delay <= 4, "Invalid repeater setting")
                adjustments[at] = delay - 1
        elif action["action"] == "use":
            require(not removed and adjustments.get(p, 0) > 0, "Unexpected setup use")
            adjustments[p] -= 1
        else:
            require(action["action"] == "destroy" and p in placed and p not in target,
                    "Illegal construction action")
            placed.remove(p)
            removed.append(p)
    require(placed == set(target) and removed == temporary[::-1] + sorted(floor),
            "Incomplete or out-of-order support cleanup")
    require(not any(adjustments.values()), "Missing repeater adjustment")
    x, y, z = protocol["inputs"][0]
    lever = [x, y+1, z]
    require(parts(target[tuple(lever)])[0] == "lever" and clicks == [
        dict(tick=warmup + 1 + i*protocol["interval"], pos=lever, action="use")
        for i in range(2*protocol["cycles"])], "Unexpected operating inputs")


def simulations(tmp, binary):
    for name, index in CASES.items():
        src = source(name)
        # Include the chunk edge in the door trial without relocating an existing trace.
        for extra in (0, 4):
            names = protocols(name)
            protocol = read(src / names[-1 if extra else 0])
            require(protocol["construct"] and protocol["cycles"] >= 2, "Need repeated placed trials")
            if len(names) == 1:
                protocol["interval"] += extra
            path = tmp / f"{name}-{extra}.json"
            dump(path, protocol)
            run = tmp / f"{name}-{extra}"
            cmd = [binary, "validate", src / "build.schem", path, run]
            subprocess.run(cmd + (["--matrix"] if index else []), check=True, cwd=ROOT,
                           stdout=subprocess.DEVNULL)
            key = f"{protocol['name']}_{index}@r0"
            result = next(r for r in read(run / "results.json") if r["fixture"] == key)
            score = result["engine"]
            require(score["first_failure"] is None and score["matched"] == score["total"] > 0, f"Simulation failed for {key}")
            fixture = read(run / "fixtures" / (key + ".json"))
            allowed = {"format", "id", "name", "transform", "ticks", "levels", "origin",
                       "size", "margin", "blocks", "stimuli"}
            require(fixture.keys() <= allowed and fixture["transform"] == "r0", "Unsupported fixture")
            cleanup = [s for s in fixture["stimuli"] if s["action"] not in ("place", "use")]
            supports = {(x, 0, z) for x in range(fixture["size"][0])
                        for z in range(fixture["size"][2])} if protocol.get("scaffold") else set()
            imported = json.loads(subprocess.check_output(
                [binary, "import", src / "build.schem"], cwd=ROOT))["fixture"]
            if name in ("three", "relay"):
                require(names[-1 if extra else 0] == f"interval-{protocol['interval']}.json", "Cadence differs from filename")
                validate_stacks(fixture, protocol, imported, name)
            else:
                require(len(cleanup) == len(supports) and
                        all(s["action"] == "destroy" and s["tick"] <= protocol["warmup"] for s in cleanup)
                        and {tuple(s["pos"]) for s in cleanup} == supports, "Invalid scaffold removal")
            trace = read(run / "engine" / (key + ".json"))
            protocol.setdefault("before", []).extend(
                [protocol["warmup"], [x, y, z], "air" if symbol == "." else imported["palette"][symbol]]
                for y, layer in enumerate(imported["layers"]) for z, row in enumerate(layer)
                for x, symbol in enumerate(row))
            if supports:
                for group in ("before", "on", "off"):
                    for _, pos, _ in protocol[group]:
                        pos[1] += 1
                protocol["before"].extend([protocol["warmup"], list(pos), "air"]
                                          for pos in sorted(supports))
            yield name, extra, fixture, protocol, trace


def phases(tmp, binary, out):
    for stage in ("place", "powered", "unpowered"):
        (out / stage / "fixtures").mkdir(parents=True)
    right = None
    for name, extra, fixture, protocol, trace in simulations(tmp, binary):
        if not extra:
            left = fixture["origin"][0] - fixture["margin"]
            require(right is None or left > right, "Fixtures or margins overlap")
            right = fixture["origin"][0] + fixture["size"][0] - 1 + fixture["margin"]
        start = protocol["warmup"]
        split = start + 3 * protocol["interval"]
        parts = [("unpowered", start, fixture["ticks"])] if extra else [
            ("place", 0, split), ("powered", split, fixture["ticks"])]
        for stage, begin, end in parts:
            part = fixture.copy()
            part["ticks"] = end - begin
            part["stimuli"] = [dict(s, tick=s["tick"] - begin) for s in fixture["stimuli"]
                               if begin < s["tick"] <= end]
            if begin:
                part["blocks"] = []
                require(part["stimuli"] and all(s["action"] == "use" for s in part["stimuli"]),
                        "Reconstruction after reload forbidden")
            dump(out / stage / "fixtures" / (fixture["id"] + ".json"), part)
            yield (stage, name), (part, protocol, trace, begin, end)


def launch(tmp, out, agent, cp):
    universe = tmp / "universe"
    for stage in ("place", "powered", "unpowered"):
        dest = out / stage
        with (dest / "capture.log").open("w") as log:
            subprocess.run(["java", "-Xmx1400m", "-XX:ActiveProcessorCount=2",
                            "-Djava.awt.headless=true", f"-javaagent:{agent}", "-cp", cp,
                            "tickwright.harness.Capture", "--fixtures", dest / "fixtures",
                            "--out", dest / "vanilla", "--universe", universe],
                           cwd=tmp, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=600)
        require("Redlab flushed and closed the server" in (dest / "capture.log").read_text(),
                "Missing flush marker")
        files = {"level.dat": universe / "tickwright/level.dat"}
        files.update({str(p.relative_to(universe / "tickwright")): p
                      for p in (universe / "tickwright").rglob("*.mca") if p.parent.name == "region"})
        require(len(files) > 1, "No chunk file saved")
        dump(dest / "save.json", {k: digest(p) for k, p in files.items()})
        print(f"{stage} completed, world saved", flush=True)


def state_at(trace, tick):
    blocks = {(x, y, z): s for x, y, z, s in trace["initial"]}
    for event in trace["entries"]:
        if event["tick"] > tick:
            break
        if event["kind"] == "set":
            pos = tuple(event["pos"])
            if event["state"] == "minecraft:air":
                blocks.pop(pos, None)
            else:
                blocks[pos] = event["state"]
    return blocks


def parts(state):
    name, _, fields = state.rstrip("]").partition("[")
    return name.removeprefix("minecraft:"), set(fields.split(",")) if fields else set()


def score(trace, checks):
    blocks = state_at(trace, 0)
    events = iter(trace["entries"])
    event = next(events, None)
    failures = []
    for tick, position, expected in sorted(checks):
        while event and event["tick"] <= tick:
            if event["kind"] == "set":
                blocks[tuple(event["pos"])] = event["state"]
            event = next(events, None)
        got = blocks.get(tuple(position), "minecraft:air")
        want, properties = parts(expected)
        actual, actual_properties = parts(got)
        if want != actual or not properties <= actual_properties:
            failures.append([tick, position, expected, got])
    return {"total": len(checks), "matched": len(checks) - len(failures),
            "first_failure": next(iter(failures), None)}


def checks_for(protocol, begin, end):
    checks = []
    warmup = protocol["warmup"]
    if not begin:
        checks.extend(protocol["before"])
    for step in range(2 * protocol["cycles"]):
        for delay, pos, want in protocol["off" if step % 2 else "on"]:
            tick = warmup + step * protocol["interval"] + delay
            if begin < tick <= end:
                checks.append([tick - begin, pos, want])
    require(checks and all(1 <= row[0] <= end - begin for row in checks), "Invalid time window")
    return checks


def check(plans, out):
    summary = {"game": "26.3", "server_sha256": vanilla.DIGEST, "driver_source_sha256": DRIVER,
               "designs": {name: {f: digest(source(name) / f)
                                   for f in ("build.schem", *protocols(name))} for name in CASES},
               "captures": [], "passed": False}
    previous = {}
    summary["persistent_chunks"] = {}
    for stage in ("place", "powered", "unpowered"):
        log = (out / stage / "capture.log").read_text()
        count = re.search(r"Loading (\d+) persistent chunks", log)
        require(count and "Redlab flushed and closed the server" in log
                and "captured 2 of 2 fixture(s)" in log and "Minecraft 26.3" in log,
                f"Incomplete server run at {stage}")
        loaded = int(count.group(1))
        require((loaded == 0) == (stage == "place"), f"Unexpected chunks at {stage}")
        summary["persistent_chunks"][stage] = loaded
    for (stage, name), (fixture, protocol, engine, begin, end) in plans.items():
        key = fixture["id"]
        require(read(out / stage / "fixtures" / (key + ".json")) == fixture, "Fixture mismatch")
        saved_files = read(out / stage / "save.json")
        x, _, z = fixture["origin"]
        region = f"dimensions/minecraft/overworld/region/r.{x // 512}.{z // 512}.mca"
        require("level.dat" in saved_files and region in saved_files, "Missing region evidence")
        if name in ("three", "relay"):
            width, _, depth = fixture["size"]
            regions = {f"dimensions/minecraft/overworld/region/r.{a // 512}.{b // 512}.mca"
                       for a in (x, x+width-1) for b in (z, z+depth-1)}
            require(regions <= saved_files.keys() and
                    all(re.fullmatch(r"[0-9a-f]{64}", h) for h in saved_files.values()),
                    "Missing or malformed checkpoint digests")
        observed = read(out / stage / "vanilla" / (key + ".json"))
        require(observed["source"] == "vanilla" and not observed.get("unsupported")
                and "order" in observed["levels"] and "order" in engine["levels"]
                and observed["origin"] == engine["origin"] == fixture["origin"]
                and observed["fixture"] == engine["fixture"] == key
                and observed["mc_version"] == engine["mc_version"] == summary["game"]
                and observed["ticks"] == fixture["ticks"] == end - begin,
                f"Mismatched capture metadata at {name}/{stage}")
        start = state_at(engine, begin)
        predicted = {"initial": [[*p, s] for p, s in sorted(start.items())],
                     "entries": [dict(e, tick=e["tick"] - begin) for e in engine["entries"]
                                 if begin < e["tick"] <= end]}
        require(len({tuple(b[:3]) for b in observed["initial"]})
                == len(observed["initial"]), "Duplicate initial positions")
        # Redlab's uninterrupted engine simulation is reproducible from the two checked-in designs.
        actual = state_at(observed, 0)
        checks = checks_for(protocol, begin, end)
        scores = [score(trace, checks) for trace in (predicted, observed)]
        before = previous.get(name)
        require((before is None) == (stage == "place"), "Unexpected phase order")
        saved = state_at(observed, end - begin)
        row = {"stage": stage, "case": name, "origin": fixture["origin"],
               "interval": protocol["interval"], "ticks": end - begin,
               "uses": sum(s["action"] == "use" for s in fixture["stimuli"]),
               "placements": sum(s["action"] == "place" for s in fixture["stimuli"]),
               "initial_blocks": len(actual), "final_blocks": len(saved),
               "restored": None if before is None else before == actual and bool(actual),
               "initial_matches": actual == start, "final_matches": saved == state_at(engine, end),
               "ordered_match": predicted["entries"] == observed["entries"],
               "event_count": len(observed["entries"]),
               "observed_sha256": digest(out / stage / "vanilla" / (key + ".json")),
               "engine": scores[0], "vanilla": scores[1]}
        if name in ("three", "relay"):
            actions = fixture["stimuli"]
            warmup = 0 if begin else protocol["warmup"]
            row["lever_uses"] = sum(s["action"] == "use" and s["tick"] > warmup for s in actions)
            row["repeater_uses"] = row["uses"] - row["lever_uses"]
            row["removals"] = sum(s["action"] == "destroy" for s in actions)
            for event in observed["entries"]:
                if event["kind"] == "set":
                    pos = event["pos"]
                    require(all(0 <= v < n for v, n in zip(pos, fixture["size"], strict=True))
                            and (pos[1] or event["tick"] <= warmup), "Write outside allowed box")
        row["passed"] = (row["restored"] is not False and row["initial_matches"]
                         and row["final_matches"] and row["ordered_match"]
                         and all(s["matched"] == s["total"] for s in scores))
        previous[name] = saved
        summary["captures"].append(row)
    summary["passed"] = len(plans) == 3 * len(CASES) and all(r["passed"] for r in summary["captures"])
    dump(out / "summary.json", summary)
    require(summary["passed"], f"Reload divergence or failed check. See {out / 'summary.json'}")



def evidence_files(plans):
    for stage in ("place", "powered", "unpowered"):
        yield f"{stage}/save.json"
        yield f"{stage}/capture.log"
    for (stage, _), (fixture, *_) in plans.items():
        for kind in ("fixtures", "vanilla"):
            yield f"{stage}/{kind}/{fixture['id']}.json"


def archive(plans, out):
    keep = ("persistent chunks", "agent patched:", "Minecraft 26.3", "captured ", "entries by ", "Redlab flushed")
    with ZipFile(out / "reload.zip", "x", compression=ZIP_DEFLATED, compresslevel=9) as bundle:
        bundle.write(out / "summary.json", "summary.json")
        hashes = {"summary.json": digest(out / "summary.json")}
        for name in evidence_files(plans):
            data = (out / name).read_bytes()
            if name.endswith(".log"):
                data = ("\n".join(s for s in data.decode().splitlines()
                                  if any(marker in s for marker in keep)) + "\n").encode()
            bundle.writestr(name, data)
            hashes[name] = sha256(data).hexdigest()
        bundle.writestr("sha256.json", json.dumps(hashes, sort_keys=True, indent=2) + "\n")


def replay(plans, out, saved):
    # Read only known paths and never overwrite generated fixtures.
    with ZipFile(saved) as bundle:
        names = bundle.namelist()
        require(len(set(names)) == len(names), "Duplicate archive members")
        expected_files = {"summary.json", *evidence_files(plans)}
        hashes = None
        if "sha256.json" in names:
            require(bundle.getinfo("sha256.json").file_size <= 65536, "Digest manifest too large")
            hashes = json.loads(bundle.read("sha256.json"))
            require(set(hashes) == expected_files, "Incomplete digest manifest")
            expected_files.add("sha256.json")
        require(not {"three", "relay"}.intersection(CASES) or hashes is not None, "Missing 3×3 digest manifest")
        require(set(names) == expected_files, "Unexpected archive files")

        def checked(name):
            require(bundle.getinfo(name).file_size <= 16 << 20, "Evidence file too large")
            data = bundle.read(name)
            require(hashes is None or sha256(data).hexdigest() == hashes[name], f"Hash mismatch {name}")
            return data

        for name in evidence_files(plans):
            data = checked(name)
            target = out / name
            if target.exists():
                require(data == target.read_bytes(), f"Archived input differs for {name}")
            else:
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(data)
        expected = json.loads(checked("summary.json"))
    check(plans, out)
    require(read(out / "summary.json") == expected, "Archived summary differs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--binary", type=Path, default=ROOT / "target/release/redlab")
    parser.add_argument("--replay", type=Path, help="Check a reload.zip offline against fresh simulations")
    parser.add_argument("--paired", action="store_true", help="Test the 2×3 door alongside the extender")
    parser.add_argument("--candidate", type=Path, help="Promoted paired campaign build directory")
    parser.add_argument("--solid", type=Path, help="Single-protocol solid door directory")
    parser.add_argument("--three", type=Path, help="3×3 directory with build.schem and interval-20/28 protocols")
    parser.add_argument("--relay", type=Path, help="3×3 relay directory with build.schem and interval-60/72 protocols")
    args = parser.parse_args()
    if args.relay:
        require(not args.three and not args.paired and not args.candidate and not args.solid, "Select one door")
        CASES.pop("door-2x2")
        CASES["relay"] = 1
        SOURCES["relay"] = args.relay.resolve()
    if args.three:
        require(not args.paired and not args.candidate and not args.solid, "Select one door")
        CASES.pop("door-2x2")
        CASES["three"] = 1
        SOURCES["three"] = args.three.resolve()
    if args.solid:
        require(not args.paired and not args.candidate, "Select one door")
        CASES.pop("door-2x2")
        CASES["solid"] = 1
        SOURCES["solid"] = args.solid.resolve()
    if args.candidate:
        require(not args.paired, "Select one door")
        CASES.pop("door-2x2")
        CASES["candidate"] = 1
        SOURCES["candidate"] = args.candidate.resolve()
    if args.paired:
        CASES.pop("door-2x2")
        CASES["paired-2x3"] = 1
    out = args.out.resolve()
    out.mkdir(parents=True)
    with TemporaryDirectory(dir=out) as scratch:
        tmp = Path(scratch)
        plans = dict(phases(tmp, args.binary.resolve(), out))
        if args.replay:
            replay(plans, out, args.replay)
        else:
            launch(tmp, out, *driver(tmp))
            check(plans, out)
            archive(plans, out)
    print(f"All reload comparisons passed. See {out / 'summary.json'}")


if __name__ == "__main__":
    main()
