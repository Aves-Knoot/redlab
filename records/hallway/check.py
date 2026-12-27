"""Permanent floor, stone hallway and staggered 2×2 door protocol."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "discoveries/door-2x2/floor"
ARCHIVE = ROOT / "evidence/hallway.zip"
AIR = "minecraft:air"
STONE = "minecraft:stone"
DELAYS = [0, 1, 2, 3, 5, 7, 11, 13, 4, 6, 9, 10, 17, 19, 23, 29]
SHIFTS = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (7, 3, 5), (16, 0, 16),
          (-9, -4, 23), (37, 12, -41), (-64, 8, 100)]
ZERO = (0, 0, 0)
CASES = [("base", "r0", ZERO)]
CASES += [(f"shift{i}", "r0", d) for i, d in enumerate(SHIFTS)]
CASES += [(f"turn{i}", "r180", d) for i, d in enumerate([ZERO]+SHIFTS[3:5])]
CASES += [("extra", t, ZERO) for t in ("r90", "r270", "mr0", "mr90", "mr180", "mr270")]
CASES += [("bare", "r0", ZERO)]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode()


def shifted(transform, x, y, z):
    """Aperture-relative coordinates along width, height and depth."""
    a, b, c = x+23, y+23, z+24
    return (c, b, a) if transform.endswith(("90", "270")) else (a, b, c)


def geometry(transform):
    def at(x, y, z):
        return shifted(transform, x, y, z)

    depth = set(range(-24, 24)) - {0}
    def face(z):
        return {at(x, y, z) for x in range(2) for y in range(2)}

    def frame(z):
        return {at(x, y, z) for u in range(2)
                for x, y in ((u, -1), (u, 2), (-1, u), (2, u))}

    return (face(0), frame(0), set.union(*(face(z) for z in depth)),
            set.union(*(frame(z) for z in depth)))


def schedule():
    # Predictions for this door only. Replay must independently confirm the
    # last change on tick 3, 20 quiet ticks, 40 hold ticks and every delay.
    t = 20
    clicks = []
    for idle in DELAYS:
        t += idle
        clicks.append(t+1)
        t += 3+20+40
    return t, clicks


def make_fixture(setup, label, transform, offset):
    raw = read(setup / "engine" / f"door_2x2_0@{transform}.json")
    grid = {tuple(b[:3]): b[3] for b in raw["initial"]}
    for e in raw["entries"]:
        if e["tick"] > 28:
            break
        if e["kind"] == "set":
            grid[tuple(e["pos"])] = e["state"]
    across_z = transform.endswith(("90", "270"))
    door = {shifted(transform, (z if across_z else x)-2, y-1, 0): s
            for (x, y, z), s in grid.items() if s != AIR}
    require(len(door) == 26, "Unexpected count")
    lever, = [p for p, b in door.items() if b.startswith("minecraft:lever[")]
    aperture, ring, hall, shell = geometry(transform)
    require(not aperture.intersection(door) and all(door[p] == STONE for p in ring), "frame")
    if label != "bare":
        door.update(dict.fromkeys(shell, STONE))
    origin = [x+d-b for x, d, b in zip((0, 100, 0), offset, shifted(transform, 0, 0, 0))]
    ticks, clicks = schedule()
    return dict(format=1, id=f"{label}@{transform}", name=label, transform=transform,
                ticks=ticks, levels=["state", "phase", "order"], size=[48]*3,
                origin=origin, margin=1, settle=0, entities=True,
                blocks=sorted([*p, s] for p, s in door.items()),
                stimuli=[dict(tick=t, action="use", pos=list(lever)) for t in clicks])


def prepare(run, binary, engine):
    (run / "fixtures").mkdir(parents=True)
    setup = run / "setup"
    subprocess.run([binary, "validate", BUILD / "layout.json", BUILD / "protocol.json",
                    setup, "--matrix"], check=True)
    for case in CASES:
        f = make_fixture(setup, *case)
        (run / "fixtures" / (f["id"]+".json")).write_bytes(encoded(f))
    subprocess.run([engine, run / "fixtures", run / "engine"], check=True)


def capture(run):
    sys.path.insert(0, str(ROOT / "scripts"))
    import vanilla
    agent, cp = vanilla.prepare(vanilla.CACHE)
    with TemporaryDirectory(dir=run) as tmp, (run / "capture.log").open("w") as log:
        subprocess.run(["java", "-Xmx1400m", "-XX:ActiveProcessorCount=2",
                        "-XX:TieredStopAtLevel=1", "-Djava.awt.headless=true",
                        f"-javaagent:{agent}", "-cp", cp, "tickwright.harness.Capture",
                        "--fixtures", run / "fixtures", "--out", run / "vanilla",
                        "--universe", Path(tmp) / "world"], cwd=tmp, stdout=log,
                       stderr=subprocess.STDOUT, check=True, timeout=900)


def dimensions(points):
    return [max(a)-min(a)+1 for a in zip(*points)]


def judge(trace, fixture, case):
    """Replay the actual input phase at source t=0, followed by completed ticks."""
    label, turn, delta = case
    name = f"{label}@{turn}"
    ticks, clicks = schedule()
    aperture, frame, passage, walls = geometry(turn)
    origin = [a+b-c for a, b, c in zip((0, 100, 0), delta, shifted(turn, 0, 0, 0))]
    require(trace.get("fixture") == fixture["id"] == name and not trace.get("unsupported")
            and trace["origin"] == fixture["origin"] == origin
            and trace["ticks"] == fixture["ticks"] == ticks, "untested or mislabeled trace")
    require(fixture["entities"] and fixture["size"] == [48]*3, "missing coverage")
    if "source" in trace:
        require(trace["source"] == "vanilla" and trace["mc_version"] == "26.3"
                and trace["levels"] == ["state", "phase", "order"]
                and "entities" in trace and [row[0] for row in trace.get("rng", [])]
                == list(range(ticks+1)), "untested server observations")
        require(not trace["entities"], "entity or drop")
    initial = {tuple(b[:3]): b[3] for b in trace["initial"]}
    require(sorted(trace["initial"]) == fixture["blocks"]
            and len(initial) == len(fixture["blocks"]), "setup changed")
    require(all(initial.get(p) == (None if label == "bare" else STONE) for p in walls),
            "incorrect wall")
    require(not passage.intersection(initial) and not aperture.intersection(initial), "blocked")
    require(all(initial.get(p) == STONE for p in frame), "open frame")
    plane = {shifted(turn, x, y, 0) for x in range(-2, 4) for y in range(-1, 4)}
    floor = {shifted(turn, x, -1, 0) for x in range(-2, 4)}
    require(initial.keys()-walls == plane-aperture
            and all(initial[p] == STONE for p in floor), "missing floor or support")
    lever, = [p for p, b in initial.items() if b.startswith("minecraft:lever[")]
    require("powered=false" in initial[lever] and fixture["stimuli"] ==
            [dict(tick=t, action="use", pos=list(lever)) for t in clicks], "bad schedule")
    writes = defaultdict(list)
    prev = 0
    for event in trace["entries"]:
        t = event["tick"]
        require(prev <= t <= ticks and t > 0, "unordered events")
        prev = t
        if event["kind"] == "set":
            writes[t].append(event)
    world = initial.copy()
    occupied = set(world) - walls
    closed_rest = None

    def apply(event):
        pos = tuple(event["pos"])
        require(pos not in walls, "wall changed")
        require(pos not in passage, "passage changed")
        require(pos not in floor, "floor changed")
        if event["state"] == AIR:
            world.pop(pos, None)
        else:
            require(pos in plane, "motion outside counted box")
            occupied.add(pos)
            world[pos] = event["state"]

    def pattern():
        return "".join("." if p not in world else "#" if world[p] == STONE else
                       "m" if world[p].startswith("minecraft:moving_piston") else "?"
                       for p in sorted(aperture))

    end = 20
    require(not any(writes[t] for t in range(1, end+1)), "did not start quiet")
    history = []
    for n, start in enumerate(clicks):
        require(start == end+DELAYS[n]+1, "incorrect stagger after observed quiescence")
        require(not any(writes[t] for t in range(end+1, start)), "not idle")
        opening = n % 2 == 1
        want = "...." if opening else "####"
        changes = iter(writes[start])
        e = next(changes, None)
        while e and e["phase"] == "input":
            apply(e)
            e = next(changes, None)
        require(world.get(lever) == initial[lever].replace("powered=false", "powered=" +
                ("false" if opening else "true")), "lever toggle missing")
        samples = [pattern()]
        last = 0
        for t in range(start, min(start+220, ticks+1)):
            old = world.copy()
            if t != start:
                changes = iter(writes[t])
                e = next(changes, None)
            while e:
                require(e["phase"] != "input", "unexpected input")
                apply(e)
                e = next(changes, None)
            age = t-start+1
            samples.append(pattern())
            if old != world or any(b.startswith("minecraft:moving_piston") for b in world.values()):
                last = age
            if age-last >= 20:
                break
        require(age-last == 20 and last <= 200, "did not settle")
        reach = max((i+1 for i, pattern_at_i in enumerate(samples) if pattern_at_i != want), default=0)
        require(reach < len(samples), "wrong aperture")
        end = t+40
        require(end <= ticks and not any(writes[j] for j in range(t+1, end+1)), "did not hold")
        if opening:
            require(all(world.get(p) == STONE for p in frame), "frame exposed")
            require(world == initial, "inexact reset")
        elif closed_rest is None:
            closed_rest = world.copy()
        else:
            require(closed_rest == world, "inexact closed reset")
        history.append(dict(to="open" if opening else "closed", input_tick=start,
                            instant=samples[0], first_three=samples[1:4], reach=reach,
                            last_change=last, hold_end=end))
    require(end == ticks, "incomplete schedule")
    return dict(events=len(trace["entries"]), open_count=len(initial)-len(walls.intersection(initial)),
                closed_count=len(closed_rest)-len(walls.intersection(initial)),
                source_count=len(initial)-len(walls.intersection(initial))-1,
                source_extent=dimensions(occupied-{lever}), full_extent=dimensions(occupied),
                with_test_shell=dimensions(occupied | (walls & initial.keys())),
                history=history)


def bench_layout(f):
    """Local exchange copy in the public rulebook's coordinates."""
    blocks = []
    for x, y, z, raw in f["blocks"]:
        if z == 24:
            name, _, props = raw.partition("[")
            cell = dict(pos=[x-23, y-23, z-24], id=name)
            if props:
                cell["props"] = dict(pair.split("=") for pair in props.rstrip("]").split(","))
            blocks.append(cell)
    return dict(initial_state="open", blocks=blocks)


def inspect(data):
    reports = {}
    wall_events = None
    for case in CASES:
        label, transform, offset = case
        name = f"{label}@{transform}"
        fixture, real, sim = [json.loads(data(f"{src}/{name}.json"))
                              for src in ("fixtures", "vanilla", "engine")]
        require(real.get("source") == "vanilla" and "source" not in sim, "missing capture")
        recorded = judge(real, fixture, case)
        calculated = judge(sim, fixture, case)
        require(recorded == calculated and real["entries"] == sim["entries"], f"divergence {name}")
        if label == "base":
            wall_events = real["entries"]
            require(bench_layout(fixture) == read(Path(__file__).with_name("door.json")),
                    "exchange layout differs")
        if label == "bare":
            require(real["entries"] == wall_events, "dependence on shell")
        reports[name] = dict(aperture_origin=[offset[0], offset[1]+100, offset[2]], **recorded)
    shell = [row for key, row in reports.items() if not key.startswith("bare@")]
    summary = dict(walled_trials=len(shell), robustness_trials=11,
                   additional_transforms=6, wall_free_control=True,
                   walled_ordered_events=sum(row["events"] for row in shell),
                   all_ordered_events=sum(row["events"] for row in reports.values()),
                   walled_cycles=sum(len(row["history"])//2 for row in shell),
                   max_open=max(t["reach"] for r in shell for t in r["history"] if t["to"] == "open"),
                   max_close=max(t["reach"] for r in shell for t in r["history"] if t["to"] == "closed"),
                   max_last_change=max(t["last_change"] for r in shell for t in r["history"]))
    require((summary["max_open"], summary["max_close"], summary["max_last_change"]) == (1, 3, 3),
            "timing regression")
    return dict(summary=summary, cases=reports)


def package(run, path):
    report = inspect(lambda key: (run / key).read_bytes())
    with ZipFile(path, "x", compression=ZIP_DEFLATED) as bundle:
        hashes = {}

        def add(key, raw):
            hashes[key] = sha256(raw).hexdigest()
            bundle.writestr(key, raw)

        for label, turn, _ in CASES:
            for folder in ("fixtures", "engine", "vanilla"):
                key = f"{folder}/{label}@{turn}.json"
                add(key, (run / key).read_bytes())
        log = (run / "capture.log").read_text().splitlines()
        keep = ("Minecraft ", "agent patched:", "entries by ", "captured ")
        add("capture-summary.txt", ("\n".join(s for s in log if s.startswith(keep))+"\n").encode())
        for file in ("layout.json", "protocol.json"):
            add(file, (BUILD / file).read_bytes())
        add("results.json", encoded(report))
        bundle.writestr("sha256.json", encoded(hashes))
    return report


def replay(path):
    with ZipFile(path) as bundle:
        hashes = json.loads(bundle.read("sha256.json"))
        require(sorted(bundle.namelist()) == sorted([*hashes, "sha256.json"]), "changed inventory")
        for key, digest in hashes.items():
            require(sha256(bundle.read(key)).hexdigest() == digest, f"changed {key}")
        for file in ("layout.json", "protocol.json"):
            require(bundle.read(file) == (BUILD / file).read_bytes(), "changed floor design")
        report = inspect(bundle.read)
        require(report == json.loads(bundle.read("results.json")), "audit mismatch")
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--run", type=Path, help="new directory for optional live run")
    parser.add_argument("--bin-dir", type=Path, default=ROOT / "target/release")
    args = parser.parse_args()
    if args.run:
        require(not args.archive.exists() and not args.run.exists(), "choose fresh output paths")
        run, binaries = args.run.resolve(), args.bin_dir.resolve()
        prepare(run, binaries / "redlab", binaries / "examples/control_trace")
        capture(run)
        report = package(run, args.archive)
    else:
        report = replay(args.archive)
    print(encoded(report["summary"]).decode(), end="")
