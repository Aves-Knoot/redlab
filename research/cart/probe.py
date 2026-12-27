"""Stock Java 26.3 minecart relay differential. See docs/CART.md for protocol and limits."""
import argparse
import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import vanilla
from reload import DRIVER, digest, dump, read, require

P1 = [2, 1, 0]
P2 = [4, 1, 1]
RAIL = [4, 1, 0]
CART = [3.5, 1.0, 0.5]
MODES = ("empty", "held", "removed")
ORIGIN = [4, 100, 4]


def fixture(mode, phase):
    # Adapted from Redstonepedia entity-cart-detector.txt (MIT), attributed in docs/CART.md.
    floor = [[x, 0, z, "minecraft:stone"] for x, z in
             [(x, 0) for x in range(6)] + [(4, 1), (4, 2)]]
    blocks = floor + [
        [*P1, "minecraft:piston[extended=false,facing=east]"],
        [*RAIL, "minecraft:detector_rail[powered=false,shape=east_west,waterlogged=false]"],
        [*P2, "minecraft:piston[extended=false,facing=south]"],
        [4, 1, 2, "minecraft:stone"]]
    stimuli = []
    push = 5 + phase
    if mode != "empty":
        stimuli.append(dict(tick=1, action="summon", pos=[0, 0, 0], at=CART, entity="minecraft:minecart"))
    for t in (push, push + 165):
        stimuli.extend([dict(tick=t, action="set", pos=[1, 1, 0], state="minecraft:redstone_block"),
                        dict(tick=t + (106 if t == push else 12), action="destroy", pos=[1, 1, 0])])
    if mode == "removed":
        stimuli.append(dict(tick=push+120+phase, action="remove_cart", pos=RAIL))
    name = f"cart_{mode}_{phase:02}"
    return dict(format=1, id=name+"@r0", name=name, transform="r0", levels=["state", "phase", "order"],
                ticks=push+200, size=[6, 2, 4], origin=ORIGIN, margin=3, blocks=blocks,
                entities=True, stimuli=sorted(stimuli, key=lambda s: s["tick"]))


def prepare(run):
    dest = run / "fixtures"
    dest.mkdir(parents=True)
    for mode in MODES:
        for phase in range(21):
            f = fixture(mode, phase)
            dump(dest / (f["id"] + ".json"), f)


def adapt(text):
    """The driver observes native entity IDs and rail output without reseeding or changing game rules."""
    replacements = [
        ('boolean trackEntities = fixture.has("entities") && fixture.get("entities").getAsBoolean();',
         'boolean trackEntities = false;'),
        ("Recording rec = new Recording(origin, min, max);",
         """Recording rec = new Recording(origin, min, max);
        JsonArray output = new JsonArray();
        long startTime = level.getGameTime();"""),
        ("""if (trackEntities) {
                    snapshotEntities(rec, t);
                    noteRng(rec, t);
                }""", """snapshotEntities(rec, t);
                output.add(level.getSignal(origin.offset(4,1,0), Direction.NORTH));"""),
        ("""if (trackEntities) {
            trace.add("entities", rec.entities);
            trace.add("rng", rec.rng);
        }""", """trace.add("entities", rec.entities);
        trace.add("signal", output);
        trace.addProperty("start", startTime);"""),
        ('case "summon" -> summon(s, origin);', '''case "summon" -> summon(s, origin);
            case "remove_cart" -> {
                var carts = level.getEntitiesOfClass(Entity.class,
                    new AABB(p.getX(),p.getY(),p.getZ(),p.getX()+1,p.getY()+1,p.getZ()+1),
                    entity -> "minecraft:minecart".equals(
                        BuiltInRegistries.ENTITY_TYPE.getKey(entity.getType()).toString()));
                if (carts.size()!=1) throw new IllegalStateException("Expected one minecart on rail");
                carts.getFirst().discard();
            }''')]
    for old, new in replacements:
        require(text.count(old) == 1, f"Driver changed at {old}")
        text = text.replace(old, new)
    return text


def capture(run):
    agent, cp = vanilla.prepare(vanilla.CACHE)
    host = subprocess.check_output(["rustc", "-vV"], text=True).split("host: ")[1].split()[0]
    packages = json.loads(subprocess.check_output(
        ["cargo", "metadata", "--offline", "--locked", "--format-version", "1",
         "--filter-platform", host], cwd=ROOT))["packages"]
    engine = next(p for p in packages if p["name"] == "tickwright-engine")
    path = Path(engine["manifest_path"]).parents[2] / "harness/src/tickwright/harness/Capture.java"
    require(digest(path) == DRIVER, "Unknown driver revision")
    with TemporaryDirectory(dir=run) as folder:
        tmp = Path(folder)
        src = tmp / "Capture.java"
        src.write_text(adapt(path.read_text()))
        subprocess.run(["javac", "-J-XX:ActiveProcessorCount=2", "-nowarn", "-cp", cp, "-d", tmp, src],
                       cwd=tmp, check=True)
        with (run / "capture.log").open("w") as log:
            subprocess.run(["java", "-Xmx1400m", "-XX:ActiveProcessorCount=2", "-XX:TieredStopAtLevel=1",
                            "-Djava.awt.headless=true", f"-javaagent:{agent}", "-cp", str(tmp)+os.pathsep+cp,
                            "tickwright.harness.Capture", "--fixtures", run / "fixtures",
                            "--out", run / "vanilla", "--universe", tmp / "universe"],
                           cwd=tmp, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=360)
        require("captured 63 of 63 fixture(s)" in (run / "capture.log").read_text(), "Incomplete capture")


def states(trace, mode, phase):
    """Reconstruct end-of-tick observations from the recorded ordered block writes."""
    grid = {tuple(b[:3]): b[3] for b in trace["initial"]}
    initial = grid.copy()
    events = iter(trace["entries"])
    entry = next(events, None)
    on = []
    piston_events = []
    samples = []
    for tick in range(1, trace["ticks"]+1):
        while entry and entry["tick"] == tick:
            p = entry["pos"]
            if entry["kind"] == "set":
                state = entry["state"]
                if state == "minecraft:air":
                    grid.pop(tuple(p), None)
                else:
                    grid[tuple(p)] = state
                if p == RAIL:
                    on.append([tick, entry["phase"], "powered=true" in state])
            elif entry["kind"] == "block_event" and p in (P1, P2):
                piston_events.append([tick, 1 if p == P1 else 2, entry["detail"]])
            entry = next(events, None)
        rail = grid[tuple(RAIL)]
        require(rail.startswith("minecraft:detector_rail["), "Missing rail")
        samples.append(15 if "powered=true" in rail else 0)
    require(entry is None, "Unordered events")
    rows = trace.get("entities", [])
    identities = {(e["n"], e["id"], e["type"]) for e in rows}
    push = 5 + phase
    removed = push+120+phase if mode == "removed" else trace["ticks"]+1
    lifetime = list(range(1, min(removed, trace["ticks"]+1))) if mode != "empty" else []
    consistent = ([e["tick"] for e in rows] == lifetime
                  and len(identities) == int(mode != "empty")
                  and all(e["type"] == "minecraft:minecart" for e in rows))
    between = [e for e in rows if e["tick"] >= push+5]
    last = between[-1]["pos"] if between else None
    displacement = max((abs(a-b) for e in between for a, b in zip(e["pos"], last)), default=0)
    speed = max((abs(x) for e in between for x in e["motion"]), default=0)
    return dict(initial_grid_restored=grid == initial,
                cart_returned=bool(rows and rows[-1]["tick"] == trace["ticks"] and rows[-1]["pos"] == CART),
                rail=on, piston_events=piston_events, identity_continuity=consistent,
                detector_samples_match="signal" not in trace or samples == trace["signal"],
                cart_samples=len(rows), rest=last, rest_range=displacement, max_speed=speed,
                payload_at_end=[list(p) for p, s in grid.items() if p[1] == 1 and s == "minecraft:stone"],
                last_signal=samples[-1])


def normalized(rows):
    # The server assigns a different global ID in each independent fixture. The within-fixture
    # serial number, type, complete motion and continuity are checked separately.
    return [{k: v for k, v in row.items() if k != "id"} for row in rows]


def difference(first, second):
    for i, (a, b) in enumerate(zip(first, second)):
        if a != b:
            return [i, a, b]
    return None if len(first) == len(second) else [len(first), len(second)]


def score(trace, mode, phase):
    """Check the timing hypothesis, including the expected failure of automatic reuse."""
    observed = states(trace, mode, phase)
    push = 5 + phase
    end = trace["ticks"]
    manual = push + 120 + phase
    drop = manual + (-phase) % 20
    expected_rail = []
    piston_events = [[push, 1, "0,5"], [push+106, 1, "1,5"], [push+165, 1, "0,5"],
                     [push+177, 1, "1,5"]]
    rechecks = []
    if mode != "empty":
        expected_rail.append([push, "block_entities", True])
        piston_events.append([push+1, 2, "0,3"])
        if mode == "removed":
            expected_rail.append([drop, "block_ticks", False])
            piston_events.append([drop, 2, "1,3"])
        rechecks = list(range(push+20, min(end, drop if mode == "removed" else end)+1, 20))
    events = trace["entries"]
    actual_checks = [e["tick"] for e in events if e["kind"] == "tick" and e["pos"] == RAIL]
    ext = [e["tick"] for e in events if e["kind"] == "set" and e["pos"] == P2
           and e["state"] == "minecraft:piston[extended=true,facing=south]"]
    observed["rechecks"] = actual_checks
    observed["output_extensions"] = ext
    observed["passed"] = all([
        observed["identity_continuity"], observed["detector_samples_match"],
        observed["initial_grid_restored"] == (mode == "empty"),
        not observed["cart_returned"],
        observed["rail"] == [e for e in expected_rail if e[0] <= end],
        observed["piston_events"] == sorted(e for e in piston_events if e[0] <= end),
        actual_checks == rechecks,
        ext == ([] if mode == "empty" else [push+1]),
        observed["rest_range"] == 0, observed["max_speed"] == 0,
        observed["rest"] == (None if mode == "empty" else [4.500000009536743, 1.0625, 0.5]),
        observed["payload_at_end"] == [[4, 1, 2 if mode == "empty" else 3]],
    ])
    return observed


def analyze(run):
    rows = {}
    for mode in MODES:
        for phase in range(21):
            f = fixture(mode, phase)
            name = f["id"] + ".json"
            require(read(run / "fixtures" / name) == f, "Different stimulus")
            java = read(run / "vanilla" / name)
            rust = read(run / "engine" / name)
            require(java["source"] == "vanilla" and java["mc_version"] == "26.3"
                    and java["fixture"] == f["id"] and java["origin"] == ORIGIN
                    and java["ticks"] == f["ticks"] and sorted(java["initial"]) == sorted(f["blocks"])
                    and java["levels"] == f["levels"], f"Bad capture {name}")
            actual = score(java, mode, phase)
            push = 5 + phase
            row = dict(mode=mode, phase=phase, java=actual, game_time_mod_20=(java["start"]+push) % 20,
                       ticks=java["ticks"], entries=len(java["entries"]), push=push,
                       matched=False)
            if mode == "held":
                row["automatic_reset"] = actual["initial_grid_restored"] and actual["cart_returned"]
            if mode == "removed":
                row["release_delay"] = (actual["rail"][-1][0] - push - 120 - phase
                                        if len(actual["rail"]) == 2 else None)
                row["excluded"] = "External cart discard and subsequent ticks are Java only"
            rows[f["id"]] = row
            if rust.get("unsupported"):
                row["unsupported"] = rust["unsupported"]
                continue
            stop = push+119+phase if mode == "removed" else f["ticks"]
            require(rust["source"].startswith("tickwright ") and rust["mc_version"] == "26.3"
                    and rust["fixture"] == f["id"] and rust["origin"] == ORIGIN and rust["ticks"] == stop
                    and rust["levels"] == f["levels"], f"Bad prediction {name}")
            reference = [e for e in java["entries"] if e["tick"] <= stop]
            entities = [e for e in java["entities"] if e["tick"] <= stop]
            errors = {
                "initial": difference(sorted(java["initial"]), sorted(rust["initial"])),
                "order": difference(reference, rust["entries"]),
                "motion": difference(normalized(entities), normalized(rust.get("entities", []))),
            }
            row.update(prediction=score(rust, mode, phase), compared_ticks=stop,
                       compared_entries=len(reference), compared_entities=len(entities),
                       mismatches={k: v for k, v in errors.items() if v is not None})
            row["matched"] = row["prediction"]["passed"] and not row["mismatches"]
    groups = {}
    for mode in MODES:
        cases = [r for r in rows.values() if r["mode"] == mode]
        groups[mode] = dict(cases=len(cases), timing_passes=sum(r["java"]["passed"] for r in cases),
                            differential_matches=sum(r["matched"] for r in cases),
                            observed_game_time_mod_20=sorted({r["game_time_mod_20"] for r in cases}),
                            extension_delays=sorted({tick - r["push"] for r in cases
                                                     for tick in r["java"]["output_extensions"]}),
                            **{k: sum(r.get(k, 0) for r in cases)
                               for k in ("ticks", "entries", "compared_ticks", "compared_entries",
                                         "compared_entities")})
    groups["held"]["automatic_returns"] = sum(r.get("automatic_reset", False) for r in rows.values())
    groups["removed"]["release_delays"] = [r["release_delay"] for r in rows.values() if r["mode"] == "removed"]
    return dict(summary=groups, cases=rows, server_sha256=vanilla.DIGEST, driver_sha256=DRIVER,
                cart_dependency=True, eligible_for_door=False,
                passed=all(r["java"]["passed"] and r["matched"] for r in rows.values()))


def evidence():
    yield "results.json"
    for mode in MODES:
        for phase in range(21):
            name = fixture(mode, phase)["id"] + ".json"
            for folder in ("fixtures", "vanilla", "engine"):
                yield folder + "/" + name


def archive(run, path):
    with ZipFile(path, "x", compression=ZIP_DEFLATED, compresslevel=8) as z:
        hashes = {}
        for name in evidence():
            data = (run / name).read_bytes()
            hashes[name] = sha256(data).hexdigest()
            z.writestr(name, data)
        z.writestr("sha256.json", json.dumps(hashes, indent=2, sort_keys=True) + "\n")


def restore(run, path):
    with ZipFile(path) as z:
        require(len(set(z.namelist())) == len(z.namelist()) and
                set(z.namelist()) == set(evidence()) | {"sha256.json"}, "Bad evidence contents")
        hashes = json.loads(z.read("sha256.json"))
        (run / "vanilla").mkdir()
        for name in evidence():
            data = z.read(name)
            require(sha256(data).hexdigest() == hashes[name], f"Changed {name}")
            if name.startswith("fixtures/"):
                require(data == (run / name).read_bytes(), f"Different input {name}")
            elif name.startswith("vanilla/"):
                (run / name).write_bytes(data)
        return hashes


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("--replay", type=Path)
    p.add_argument("--archive", type=Path)
    p.add_argument("--engine", type=Path, help="prebuilt cart-detector")
    args = p.parse_args()
    run = args.run.resolve()
    require(not run.exists(), "Use a fresh run directory")
    prepare(run)
    hashes = None
    if args.replay:
        hashes = restore(run, args.replay)
    else:
        capture(run)
    command = ([args.engine.resolve()] if args.engine else
               ["cargo", "run", "--release", "--locked", "-j1", "--"])
    subprocess.run([*command, run / "fixtures", run / "engine"], cwd=HERE, check=True)
    result = analyze(run)
    dump(run / "results.json", result)
    if args.archive:
        archive(run, args.archive)
    if hashes:
        for name in evidence():
            require(digest(run / name) == hashes[name], f"Replay differs at {name}")
    print(json.dumps(result["summary"], indent=2))
    require(result["passed"], "Experimental disagreement, review cases in results.json")


if __name__ == "__main__":
    main()
