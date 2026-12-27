"""One-cart returns with a loaded sticky output. See docs/CART_RETURN.md."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "cart"))
import probe
from reload import DRIVER, digest, dump, read, require
import vanilla

ORIGINS = [[4, 100, 4], [14, 110, 14]]
DIRECTIONS = ("east", "south", "west", "north")
HOLDS = (15, 27, 41)
FIRST = 33
CYCLES = 6
STONE = "minecraft:stone"
AIR = "minecraft:air"


def pos(x, y, rotation):
    return [[x, y, 0], [0, y, x], [3-x, y, 0], [0, y, 3-x]][rotation]


def build(mode, rotation, offset, hold, cycles=CYCLES):
    """The template uses x along the track, y=0 for the temporary foundation."""
    east = DIRECTIONS[rotation]
    west = DIRECTIONS[(rotation+2) % 4]
    clicks = []

    def put(tick, x, y, item, face="up", look=east):
        hit = {"up": [8, 16, 8], "north": [8, 8, 0], "west": [0, 8, 8],
               "south": [8, 8, 16], "east": [16, 8, 8]}[face]
        clicks.append(dict(tick=tick, action="place", pos=pos(x, y, rotation), item=item, look=look,
                           face=face, hit=hit, pitch=0, sneak=True))

    def remove(tick, x, y):
        clicks.append(dict(tick=tick, action="destroy", pos=pos(x, y, rotation)))

    for x in range(4):
        put(x+1, x, 0, "stone")
    put(5, 0, 1, "piston", look=west)
    put(6, 3, 1, "stone")
    if mode != "flat":
        put(7, 3, 2, "detector_rail")
    put(8, 2, 1, "detector_rail")
    put(9, 1, 1, "powered_rail")
    if mode != "empty":
        put(10, 1, 2, "minecart")
    remove(11, 1, 2)
    if mode not in ("ridge", "flat"):
        remove(12, 3, 3)
    put(13, 2, 2, "sticky_piston")
    put(14, 2, 3, "stone", face=west)
    remove(15, 0, 1)
    put(16, 1, 1, "lever", face=west, look=west)
    remove(17, 3, 1)
    for x in range(4):
        remove(18+x, x, 0)
    for i in range(cycles*2):
        clicks.append(dict(tick=FIRST+i*hold, action="use", pos=pos(0, 1, rotation)))
    name = f"uphill_{mode}_{offset}_{hold}"
    transform = f"r{rotation*90}"
    return dict(format=1, id=name+"@"+transform, name=name, transform=transform, origin=ORIGINS[offset],
                levels=["state", "phase", "order"], ticks=FIRST-1+2*hold*cycles, margin=3,
                size=[1, 4, 4] if rotation % 2 else [4, 4, 1],
                blocks=[[*pos(x, 0, rotation), STONE] for x in range(4)],
                entities=True, stimuli=clicks, detector=pos(2, 2, rotation))


def predict(fixture):
    """Tickwright lacks the minecart item action. Model it at the flat rail center only."""
    result = deepcopy(fixture)
    for i, s in enumerate(result["stimuli"]):
        if s.get("item") == "minecart":
            x, y, z = s["pos"]
            result["stimuli"][i] = dict(tick=s["tick"], action="summon", entity="minecraft:minecart",
                                        pos=[0, 0, 0], at=[x+0.5, y+0.0625, z+0.5])
    return result


def cases():
    for rotation in range(4):
        for offset in range(2):
            for hold in HOLDS:
                yield "return", rotation, offset, hold
            for mode in ("empty", "ridge", "flat"):
                yield mode, rotation, offset, 27
            yield "short", rotation, offset, 10


def prepare(run):
    for folder in ("fixtures", "prediction"):
        (run / folder).mkdir(parents=True)
    for params in cases():
        f = build(*params)
        dump(run / "fixtures" / (f["id"]+".json"), f)
        dump(run / "prediction" / (f["id"]+".json"), predict(f))


def driver(original):
    text = probe.adapt(original)
    old = 'level.getSignal(origin.offset(4,1,0), Direction.NORTH)'
    new = 'level.getSignal(origin.offset(pos(fixture.getAsJsonArray("detector"))), Direction.DOWN)'
    require(text.count(old) == 1, "Changed signal probe")
    return text.replace(old, new)


def capture(run):
    agent, cp = vanilla.prepare(vanilla.CACHE)
    host = subprocess.check_output(["rustc", "-vV"], text=True).split("host: ")[1].split()[0]
    packages = json.loads(subprocess.check_output(
        ["cargo", "metadata", "--offline", "--locked", "--format-version", "1",
         "--filter-platform", host], cwd=ROOT))["packages"]
    engine = next(p for p in packages if p["name"] == "tickwright-engine")
    path = Path(engine["manifest_path"]).parents[2] / "harness/src/tickwright/harness/Capture.java"
    require(digest(path) == DRIVER, "Unknown capture revision")
    with TemporaryDirectory(dir=run) as folder:
        tmp = Path(folder)
        src = tmp / "Capture.java"
        src.write_text(driver(path.read_text()))
        subprocess.run(["javac", "-J-XX:ActiveProcessorCount=2", "-nowarn", "-cp", cp, "-d", tmp, src],
                       cwd=tmp, check=True)
        with (run / "capture.log").open("w") as log:
            subprocess.run(["java", "-Xmx1400m", "-XX:ActiveProcessorCount=2", "-XX:TieredStopAtLevel=1",
                            "-Djava.awt.headless=true", f"-javaagent:{agent}", "-cp", str(tmp)+os.pathsep+cp,
                            "tickwright.harness.Capture", "--fixtures", run / "fixtures",
                            "--out", run / "vanilla", "--universe", tmp / "universe"],
                           cwd=tmp, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=480)
        total = len(list((run / "fixtures").glob("*.json")))
        require(f"captured {total} of {total} fixture(s)" in (run/"capture.log").read_text(),
                "Incomplete capture")


def variants():
    for rotation in range(4):
        for offset in range(2):
            for period in (23, 38, 51):
                yield "impulse", rotation, offset, period
            for mode in ("absent", "double", "early", "incline"):
                yield mode, rotation, offset, 19 if mode == "early" else 38
            for hold in (15, 27):
                yield "clear", rotation, offset, hold


def variant(mode, rotation, offset, delay):
    """Reverse P1 after one game tick. Clear is the unobstructed slope control."""
    clear = mode == "clear"
    slope = clear or mode == "incline"
    size = 6 if clear else 4 if slope else 3
    width = size - 4 if rotation >= 2 else 0
    east = DIRECTIONS[rotation]
    west = DIRECTIONS[(rotation + 2) % 4]
    f = build("return" if slope else "flat", rotation, offset, delay)
    c = []
    for st in f["stimuli"]:
        if st["tick"] >= FIRST or (not slope and st["tick"] in (4, 6, 17, 21)):
            continue
        if (clear and st["tick"] in (13, 14, 17)) or (mode == "absent" and st["tick"] == 10):
            continue
        c.append(st)
    if clear:
        def step(tick, x, y, item, look):
            c.append(dict(tick=tick, action="place", pos=pos(x, y, rotation), item=item, look=look,
                          face="up", hit=[8, 16, 8], pitch=0, sneak=True))

        c.append(dict(tick=13, action="destroy", pos=pos(3, 1, rotation)))
        step(14, 3, 0, "sticky_piston", west)
        step(17, 4, 0, "stone", east)
        for x in (4, 5):
            c.append(dict(tick=18+x, action="destroy", pos=pos(x, 0, rotation)))
    period = 2*delay if clear else delay
    hold = delay if clear else 2 if mode == "double" else 1
    for i in range(CYCLES):
        for edge in (0, hold):
            c.append(dict(tick=FIRST+i*period+edge, action="use", pos=pos(0, 1, rotation)))

    def shift(p):
        p[2*(rotation % 2)] += width
        return p

    for st in c:
        shift(st["pos"])
    name = f"cart_{mode}_{offset}_{delay}"
    f.update(name=name, id=name+"@"+f["transform"], ticks=FIRST-1+CYCLES*period,
             size=[1, 4, size] if rotation % 2 else [size, 4, 1],
             blocks=[[*shift(pos(x, 0, rotation)), STONE] for x in range(size)],
             stimuli=sorted(c, key=lambda e: e["tick"]), detector=shift(f["detector"]))
    return f


def prepare_variants(run):
    for folder in ("fixtures", "prediction"):
        (run / folder).mkdir(parents=True)
    for params in variants():
        f = variant(*params)
        dump(run / "fixtures" / (f["id"]+".json"), f)
        dump(run / "prediction" / (f["id"]+".json"), predict(f))


def check(t, f, mode, r):
    """Score the same contract in both backends. Coordinates are fixture-local."""
    require(t["mc_version"] == "26.3" and t["fixture"] == f["id"] and t["origin"] == f["origin"]
            and t["ticks"] == f["ticks"] and sorted(t["initial"]) == sorted(f["blocks"])
            and t["levels"] == f["levels"], "Trace metadata")
    grid = {tuple(b[:3]): b[3] for b in t["initial"]}
    length = f["size"][2*(r % 2)]

    def point(x, y):
        p = pos(x, y, r)
        if r >= 2:
            p[2*(r % 2)] += length-4
        return tuple(p)

    direction, reverse = DIRECTIONS[r], DIRECTIONS[(r+2) % 4]
    p1, lever, rail = point(0, 2), point(0, 1), point(2, 2)
    clear = mode == "clear"
    output = direction if clear else reverse
    p2, home, away = ([point(x, 1) for x in (3, 4, 5)] if clear
                      else [point(x, 3) for x in (2, 1, 0)])
    shape = (f"ascending_{direction}" if length >= 4 and mode != "flat"
             else "north_south" if r % 2 else "east_west")
    baseline = {
        lever: f"minecraft:lever[face=wall,facing={reverse},powered=false]",
        point(1, 1): STONE, point(2, 1): STONE, home: STONE,
        p1: f"minecraft:piston[extended=false,facing={direction}]",
        p2: f"minecraft:sticky_piston[extended=false,facing={output}]",
        rail: f"minecraft:detector_rail[powered=false,shape={shape},waterlogged=false]",
    }
    if length >= 4:
        baseline[point(3, 2)] = STONE
    if mode == "ridge":
        top = "north_south" if r % 2 else "east_west"
        baseline[point(3, 3)] = f"minecraft:detector_rail[powered=false,shape={top},waterlogged=false]"
    uses = [s["tick"] for s in f["stimuli"] if s["action"] == "use"]
    starts = uses[::2]
    period = starts[1]-starts[0]
    ends = [tick+period-1 for tick in starts]
    samples = t.get("entities", [])
    get_cart = {e["tick"]: e["pos"] + e["motion"] for e in samples}
    present = mode not in ("empty", "absent")
    lifetime = list(range(10, t["ticks"]+1)) if present else []
    identity = ([e["tick"] for e in samples] == lifetime and
                len({(e["n"], e["id"]) for e in samples}) == int(present)
                and all(e["type"] == "minecraft:minecart" for e in samples))
    stationed = [get_cart.get(tick) for tick in ends]
    seeded = get_cart.get(FIRST-1)
    center = [x+0.5 for x in point(1, 2)]
    center[1] = 2
    on_station = bool(present and seeded == center+[0]*3 and all(v and v[3:] == [0]*3 and
                          all(abs(a-b) < 0.02 for a, b in zip(v[:3], seeded[:3])) for v in stationed))
    repeated = on_station and all(v == stationed[0] for v in stationed)
    ev = iter(t["entries"])
    e = next(ev, None)
    rise, fall, strokes, pulls, payload, resets, samples_out, lever_edges = [], [], [], [], [], [], [], []
    restored, input_pushes = [], []
    in_bounds = True
    for tick in range(1, t["ticks"]+1):
        while e and e["tick"] == tick:
            p = tuple(e["pos"])
            if e["kind"] == "set":
                state = e["state"]
                if state == AIR:
                    grid.pop(p, None)
                else:
                    grid[p] = state
                if tick >= FIRST:
                    in_bounds &= all(0 <= x < limit for x, limit in zip(p, f["size"])) and p[1] >= 1
                    if p == home and state == STONE:
                        restored.append(tick)
                    if p == p1 and "extended=true" in state:
                        input_pushes.append(tick)
                    if p == lever:
                        lever_edges.append([tick, "powered=true" in state])
                    if p == rail:
                        (rise if "powered=true" in state else fall).append([tick, e["phase"]])
                    if p == away and state == STONE:
                        payload.append(tick)
            if e["kind"] == "block_event" and p == p2:
                (strokes if e["detail"].startswith("0,") else pulls).append(tick)
            e = next(ev, None)
        samples_out.append(15 if "powered=true" in grid.get(rail, "") else 0)
        if tick == FIRST-1:
            require(grid == baseline, f"Placement mismatch {f['id']}")
        if tick in ends:
            resets.append(grid == baseline)
    require(e is None, "Event order")
    observed = "signal" not in t or samples_out == t["signal"]
    good = identity and in_bounds and observed and lever_edges == [[v, i%2 == 0] for i, v in enumerate(uses)]
    hold = uses[1] - uses[0]
    due = [v + 20*(1+hold//20) for v in starts]
    success = all([good, repeated, all(resets), input_pushes == starts,
                   pulls == due, restored == [v+2 for v in due],
                   rise == [[v, "block_entities"] for v in starts],
                   strokes == [v+1 for v in starts], payload == [v+3 for v in starts],
                   len(pulls) == CYCLES, fall == [[v, "block_ticks"] for v in pulls],
                   all(a < b <= c-2 for a, b, c in zip(starts, pulls, ends))])
    return dict(valid=good, reusable=success, blocks=len(baseline), occupied_reset=resets,
                entity_identity=identity, sampled_reset=repeated, seeded=seeded, stops=stationed,
                exact_seed_reset=present and all(v == seeded for v in stationed),
                rise=rise, fall=fall, strokes=strokes, pulls=pulls, payload=payload,
                restored=restored, input_pushes=input_pushes,
                max_cart_base_y=max((e["pos"][1] for e in samples), default=None))


def analyze(run):
    results = {}
    counts = {}
    for folder, generate, make in (("uphill", cases, build), ("variant2", variants, variant)):
        base = run / folder
        for args in generate():
            mode, rotation, offset, delay = args
            f = make(*args)
            name = f["id"] + ".json"
            require(read(base/"fixtures"/name) == f and read(base/"prediction"/name) == predict(f),
                    f"Different stimuli {name}")
            j = read(base/"vanilla"/name)
            r = read(base/"engine"/name)
            require(j["source"] == "vanilla" and "signal" in j and r["source"].startswith("tickwright"),
                    f"Trace source {name}")
            java, engine = [check(t, f, mode, rotation) for t in (j, r)]
            e = probe.difference(j["entries"], r["entries"])
            c = probe.difference(probe.normalized(j["entities"]), probe.normalized(r.get("entities", [])))
            matched = e is None and c is None
            results[f["id"]] = dict(java=java, engine=engine, order_difference=e,
                                    cart_difference=c, matched=matched, mode=mode, parameter=delay)
            require(java["valid"] and engine["valid"], f"Invalid observations in {name}")
            counts.setdefault(mode, Counter()).update(
                cases=1, java=int(java["reusable"]), engine=int(engine["reusable"]),
                matched=int(matched), ticks=f["ticks"], events=len(j["entries"]),
                samples=len(j["entities"]), predicted_events=len(r["entries"]))
    return dict(summary=counts, cases=results, server_sha256=vanilla.DIGEST, driver_sha256=DRIVER,
                automatic_return_cases=sum(c["java"] for c in counts.values()),
                exact_comparisons=sum(c["matched"] for c in counts.values()), reload_tested=False,
                integrated_door=False)


def evidence():
    yield "results.json"
    for folder, generate, make in (("uphill", cases, build), ("variant2", variants, variant)):
        for args in generate():
            name = make(*args)["id"] + ".json"
            for category in ("fixtures", "prediction", "engine", "vanilla"):
                yield "/".join([folder, category, name])


def archive(run, path):
    hashes = {}
    with ZipFile(path, "x", compression=ZIP_DEFLATED, compresslevel=8) as z:
        for name in evidence():
            data = (run / name).read_bytes()
            hashes[name] = sha256(data).hexdigest()
            z.writestr(name, data)
        z.writestr("sha256.json", json.dumps(hashes, indent=2, sort_keys=True)+"\n")


def restore(run, path, rerun=False):
    with ZipFile(path) as z:
        names = set(evidence())
        hashes = json.loads(z.read("sha256.json"))
        require(len(z.namelist()) == len(names)+1 and set(z.namelist()) == names | {"sha256.json"}
                and set(hashes) == names, "Unexpected archive contents")
        for name in names:
            data = z.read(name)
            require(sha256(data).hexdigest() == hashes[name], f"Changed {name}")
            dest = run / name
            if "/fixtures/" in name or "/prediction/" in name:
                require(dest.read_bytes() == data, f"Different fixtures {name}")
            elif "/vanilla/" in name or ("/engine/" in name and not rerun):
                dest.parent.mkdir(exist_ok=True)
                dest.write_bytes(data)
        return hashes


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--replay", type=Path)
    src.add_argument("--live", action="store_true")
    p.add_argument("--archive", type=Path)
    p.add_argument("--engine", type=Path, help="run a prebuilt cart-detector")
    p.add_argument("--simulate", action="store_true", help="recompute predictions even on replay")
    args = p.parse_args()
    run = args.run.resolve()
    require(not run.exists(), "Use a new run directory")
    prepare(run/"uphill")
    prepare_variants(run/"variant2")
    rerun = args.live or args.simulate or args.engine is not None
    hashes = restore(run, args.replay, rerun) if args.replay else None
    for base in (run/"uphill", run/"variant2"):
        if args.live:
            capture(base)
        if rerun:
            command = ([args.engine.resolve()] if args.engine else
                       ["cargo", "run", "--release", "--locked", "-j1", "--"])
            subprocess.run([*command, base/"prediction", base/"engine"], cwd=probe.HERE, check=True)
    results = analyze(run)
    dump(run/"results.json", results)
    if hashes:
        for name in evidence():
            require(digest(run/name) == hashes[name], f"Replay differs at {name}")
    if args.archive:
        archive(run, args.archive)
    print(json.dumps(results["summary"], indent=2))


if __name__ == "__main__":
    main()
