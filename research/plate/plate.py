"""Two minecart elevators feeding a gold weighted plate. See docs/PLATE.md."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "cart_return"))
import study
from study import DRIVER, probe, read, dump, require, vanilla, digest

ORIGINS = [[4, 100, 4], [14, 110, 14]]
DIRS = ("east", "south", "west", "north")
STONE = "minecraft:stone"
AIR = "minecraft:air"
FIRST = 57
CYCLES = 5


def pos(x, y, z, r, loaded=False):
    end = 2 if loaded else 1
    return [[x, y, z], [end-z, y, x], [2-x, y, end-z], [z, y, 2-x]][r]


def build(mode, r, offset, hold, cycles=CYCLES):
    east = DIRS[r]
    south = DIRS[(r+1) % 4]
    stimuli = []
    short = mode == "bare"
    loaded = mode == "load"
    side = mode not in ("bottom", "bare")
    handle = (1, 1, 1) if side else (1, 0, 0)
    ytrack = 2 if short else 3
    scaffold = ytrack-1

    def put(t, x, y, z, item, face="up", pitch=0):
        hit = {"up": [8, 16, 8], "down": [8, 0, 8], "north": [8, 8, 0], "west": [0, 8, 8],
               "south": [8, 8, 16], "east": [16, 8, 8]}[face]
        stimuli.append(dict(tick=t, action="place", pos=pos(x, y, z, r, loaded), item=item, look=east,
                            face=face, hit=hit, pitch=pitch, sneak=True))

    def remove(t, x, y, z):
        stimuli.append(dict(tick=t, action="destroy", pos=pos(x, y, z, r, loaded)))

    put(1, 0, 0, 0, "sticky_piston", pitch=90)
    put(2, 1, 0, 0, "stone")
    put(3, 2, 0, 0, "sticky_piston", pitch=90)
    if not short:
        put(4, 0, 1, 0, "stone")
        put(5, 1, 1, 0, "glass" if mode != "solid" else "stone")
        put(6, 2, 1, 0, "stone")
    put(7, 0, scaffold, 0, "stone", south)
    put(8, 2, scaffold, 0, "stone", south)
    put(9, 0, scaffold, 1, "rail")
    put(10, 2, scaffold, 1, "rail")
    if mode != "straight":
        put(11, 1, scaffold, 0, "rail")
    put(12, 0, scaffold, 0, "rail")
    put(13, 2, scaffold, 0, "rail")
    if mode != "empty":
        put(14, 2 if mode == "swap" else 0, ytrack, 0, "minecart")
    if mode not in ("empty", "one"):
        put(15, 0 if mode == "swap" else 2, ytrack, 0, "minecart")
    remove(17, 0, ytrack, 0)
    remove(18, 2, ytrack, 0)
    if mode != "straight":
        remove(19, 1, ytrack, 0)
    remove(20, 0, ytrack, 1)
    remove(21, 2, ytrack, 1)
    remove(22, 0, scaffold, 1)
    remove(23, 2, scaffold, 1)
    for x in range(3):
        remove(24+x, x, 0, 0)
    put(27, 1, 1, 0, "lever", south if side else "down", 0 if side else -90)

    def use(t):
        stimuli.append(dict(tick=t, action="use", pos=pos(*handle, r, loaded)))

    use(28)
    put(33, 1, scaffold, 0, "heavy_weighted_pressure_plate" if mode == "iron" else "light_weighted_pressure_plate")
    if loaded:
        put(34, 1, 2, 0, "stone", south)
        put(35, 1, 2, 1, "stone", south)
        put(36, 1, 2, 1, "redstone")
        put(37, 1, 2, 2, "redstone")
    for i in range(cycles*2):
        use(FIRST+i*hold)
    name = f"plate_{mode}_{offset}_{hold}"
    transform = f"r{r*90}"
    size = [2, 5, 3] if r % 2 else [3, 5, 2]
    if loaded:
        size = [3, 5, 3]
    detector = pos(1, ytrack, 0, r, loaded)
    initial = [pos(x, 0, 0, r, loaded) for x in range(3)]
    return dict(format=1, id=name+"@"+transform, name=name, transform=transform, origin=ORIGINS[offset],
                levels=["state", "phase", "order"], ticks=FIRST-1+2*hold*cycles, margin=3,
                size=size, detector=detector,
                blocks=[[*xyz, STONE] for xyz in initial], entities=True, stimuli=stimuli)


def predict(f, r):
    """Predict after shaping. The engine cannot place a curve."""
    t = dict(f)
    t["stimuli"] = [s for s in t["stimuli"] if not 9 <= s["tick"] <= 21]
    for s in f["stimuli"]:
        if s.get("item") == "minecart":
            x, y, z = s["pos"]
            cx, _, cz = pos(1, 3, 1, r, "load" in f["name"])
            shift = 0 if "straight" in f["name"] else 0.25
            t["stimuli"].append(dict(tick=s["tick"]+3, action="summon", entity="minecraft:minecart",
                                     pos=[0, 0, 0], at=[x+0.5+shift*(cx-x), y+0.0625, z+0.5+shift*(cz-z)]))
    t["stimuli"].sort(key=lambda s: s["tick"])
    return t


def cases():
    for r in range(4):
        for offset in range(2):
            for hold in (15, 17, 23, 37):
                yield "both", r, offset, hold
            for mode in ("load", "swap", "iron", "empty", "one", "straight", "bare", "bottom", "solid"):
                yield mode, r, offset, 23


def prepare(run):
    for folder in ("fixtures", "direct", "prediction"):
        (run / folder).mkdir(parents=True)
    for args in cases():
        f = build(*args)
        name = f["id"]+".json"
        dump(run/"fixtures"/name, f)
        dump(run/"direct"/name, study.predict(f))
        dump(run/"prediction"/name, predict(f, args[1]))


def simulate(run, binary):
    command = ([binary.resolve()] if binary else ["cargo", "run", "--release", "--locked", "-j1", "--"])
    for src, dst in (("direct", "coverage"), ("prediction", "engine")):
        subprocess.run([*command, run/src, run/dst], cwd=probe.HERE, check=True)


def capture(run):
    # HotSpot reads _JAVA_OPTIONS after command-line flags. Limit the existing driver to one CPU.
    os.environ["_JAVA_OPTIONS"] = "-XX:ActiveProcessorCount=1 -XX:+UseSerialGC"
    os.environ["CARGO_BUILD_JOBS"] = "1"
    study.capture(run)


def power(state):
    return int(state.split("power=")[1].split(",")[0].rstrip("]"))


def score(f, trace, mode, rotation, hold, shaped=False, *, centered=(), seat_tick=26):
    require(trace["mc_version"] == "26.3" and trace["fixture"] == f["id"] and
            trace["ticks"] == f["ticks"] and trace["origin"] == f["origin"] and
            trace["levels"] == f["levels"] and sorted(trace["initial"]) == sorted(f["blocks"]),
            "Trace metadata")
    loaded = mode == "load"
    lower = mode == "bare"
    y = 2 if lower else 3
    plate = tuple(f["detector"])
    lever = tuple(next(s["pos"] for s in f["stimuli"] if s["action"] == "use"))
    starts = list(range(FIRST, f["ticks"]+1, 2*hold))
    rest = [a+2*hold-1 for a in starts]
    down = [a+hold-1 for a in starts]

    def p(x, h, z=0):
        return tuple(pos(x, h, z, rotation, loaded))

    carts = [s for s in f["stimuli"] if s.get("item") == "minecart"]
    count = len(carts)
    expected = []
    for index, click in enumerate(carts):
        x, _, z = click["pos"]
        cx, _, cz = p(1, y, 0 if index in centered else 1)
        delta = 0 if mode == "straight" else 0.25
        expected.append([x+0.5+delta*(cx-x), y, z+0.5+delta*(cz-z)])
    rows = trace.get("entities", [])
    positions = {}
    identities = set()
    for row in rows:
        identities.add((row["n"], row["id"], row["type"]))
        positions.setdefault(row["tick"], []).append(row["pos"]+row["motion"])
    lifetime = [(t, n) for t in range(14, f["ticks"]+1)
                for n, cart in enumerate(carts) if t >= cart["tick"]+(3 if shaped else 0)]
    consistent = (lifetime == [(row["tick"], row["n"]) for row in rows]
                  and len(identities) == len({row["id"] for row in rows}) == count
                  and all(row["type"] == "minecraft:minecart" for row in rows))
    grounded = [xyz+[0, 0, 0] for xyz in expected]
    raised = [[x, h+1, z, 0, 0, 0] for x, h, z in expected]
    seated = positions.get(seat_tick, []) == grounded and positions.get(FIRST-1, []) == raised
    cart_down = [positions.get(t, []) == grounded for t in down]
    cart_reset = [positions.get(t, []) == raised for t in rest]
    grid = {tuple(b[:3]): b[3] for b in trace["initial"]}
    moves, inputs, transitions, resets, checks = [], [], [], [], []
    dust = [[] for _ in range(2)]
    wire_positions = [p(1, y, i) for i in (1, 2)] if loaded else []
    values = []
    itr = iter(trace["entries"])
    event = next(itr, None)
    bounds = True
    loaded_ok = True
    for tick in range(1, f["ticks"]+1):
        while event and event["tick"] == tick:
            where = tuple(event["pos"])
            if event["kind"] == "set":
                state = event["state"]
                if state == AIR:
                    grid.pop(where, None)
                else:
                    grid[where] = state
                if tick >= FIRST:
                    if state != AIR and where not in active:
                        bounds = False
                    if where == lever:
                        inputs.append([tick, "powered=true" in state])
                    if where == plate:
                        transitions.append([tick, event["phase"], power(state) if "power=" in state else -1])
                    if where in wire_positions:
                        dust[wire_positions.index(where)].append(
                            [tick, power(state) if "power=" in state else -1])
            elif tick >= FIRST:
                if event["kind"] == "tick" and where == plate:
                    checks.append(tick)
                if event["kind"] == "block_event":
                    moves.append([tick, list(where), event["detail"]])
            event = next(itr, None)
        if tick == FIRST-1:
            initial = grid.copy()
            active = set(grid)
        if tick in rest:
            resets.append(grid == initial)
        value = power(grid[plate]) if "power=" in grid.get(plate, "") else 0
        values.append(value)
        if loaded and tick >= FIRST-1:
            loaded_ok &= all("redstone_wire[" in grid.get(where, "") and
                             power(grid[where]) == max(value-i, 0) for i, where in enumerate(wire_positions))
    require(event is None, "Unordered event trace")
    body = {p(1, 1): STONE, plate: "minecraft:"+("heavy" if mode == "iron" else "light")
            +"_weighted_pressure_plate[power=0]"}
    for x in (0, 2):
        body[p(x, 1)] = "minecraft:sticky_piston[extended=true,facing=up]"
        body[p(x, 2)] = "minecraft:piston_head[facing=up,short=false,type=sticky]"
        if not lower:
            body[p(x, 3)] = STONE
    if not lower:
        body[p(1, 2)] = STONE if mode == "solid" else "minecraft:glass"
    if loaded:
        body[p(1, 2, 1)] = body[p(1, 2, 2)] = STONE
    placed = (all(initial.get(loc) == state for loc, state in body.items())
              and set(initial) == set(body) | {lever} | set(wire_positions)
              and initial.get(lever, "").startswith("minecraft:lever[")
              and "powered=true" in initial[lever])
    sample_ok = trace.get("signal", values) == values
    scheduled = [[t, i%2 == 1] for i, t in enumerate(range(FIRST, f["ticks"]+1, hold))]
    motor = [[t, list(p(x, 1)), "0,1" if lifted else "1,1"] for t, lifted in scheduled for x in (0, 2)]
    expected_edges = []
    for t in starts:
        # A recheck concurrent with lifting runs before the moving block entities.
        clear = t+7+10*((hold-7)//10+1)
        expected_edges.extend([[t+7, "entities", 1], [t+17, "block_ticks", 2], [clear, "block_ticks", 0]])
    valid = all([consistent, seated, placed, sample_ok, loaded_ok, bounds, inputs == scheduled])
    accepted = all([valid, count == 2, all(cart_down), all(cart_reset), all(resets),
                    sorted(moves) == sorted(motor), transitions == expected_edges])
    return dict(accepted=accepted, valid=valid, placements=placed, stationed=seated,
                identity=consistent, reset=cart_reset, landed=cart_down, grid_reset=resets,
                legal_input=inputs == scheduled, piston_events=moves, levels=transitions,
                sampled_signal=sample_ok, dust=dust, loaded_output=loaded_ok, checks=checks,
                in_bounds=bounds, blocks_including_heads=len(initial))


def compare(j, r, start):
    def grid(t):
        cells = {tuple(b[:3]): b[3] for b in t["initial"]}
        for e in t["entries"]:
            if e["tick"] >= start:
                break
            if e["kind"] == "set":
                if e["state"] == AIR:
                    cells.pop(tuple(e["pos"]), None)
                else:
                    cells[tuple(e["pos"])] = e["state"]
        return cells

    def entries(t):
        return [e for e in t["entries"] if e["tick"] >= start]

    def carts(t):
        return probe.normalized([e for e in t.get("entities", []) if e["tick"] >= start])

    actual = entries(j)
    samples = carts(j)
    order_diff = probe.difference(actual, entries(r))
    cart_diff = probe.difference(samples, carts(r))
    aligned = grid(j) == grid(r)
    return dict(matched=aligned and order_diff is None and cart_diff is None,
                grid_aligned=aligned, order_difference=order_diff, cart_difference=cart_diff,
                entries=len(actual), samples=len(samples), ticks=j["ticks"]-start+1)


def analyze(run):
    results = {}
    totals = Counter()
    groups = {}
    for mode, rotation, offset, hold in cases():
        f = build(mode, rotation, offset, hold)
        name = f["id"]+".json"
        for folder, expected in (("fixtures", f), ("prediction", predict(f, rotation)),
                                 ("direct", study.predict(f))):
            require(read(run/folder/name) == expected, f"Different fixture {name}")
        java, engine, direct = [read(run/folder/name) for folder in ("vanilla", "engine", "coverage")]
        require(java["source"] == "vanilla" and "signal" in java, "Missing Java observations")
        j = score(f, java, mode, rotation, hold)
        result = dict(java=j)
        for key, t, start in (("direct", direct, 1), ("shaped", engine, 24)):
            if "unsupported" in t:
                result[key] = dict(unsupported=t["unsupported"], accepted=False, matched=False)
            else:
                require(t["source"].startswith("tickwright"), f"Wrong backend {name}")
                outcome = score(f, t, mode, rotation, hold, shaped=key == "shaped")
                result[key] = {**outcome, **compare(java, t, start)}
        results[f["id"]] = result
        shaped = result["shaped"]
        row = Counter(trials=1, java=int(j["accepted"]), engine=int(shaped["accepted"]),
                      direct_matches=int(result["direct"]["matched"]), matches=int(shaped["matched"]),
                      unsupported_direct=int("unsupported" in result["direct"]),
                      unsupported_shaped=int("unsupported" in shaped), ticks=java["ticks"],
                      entries=len(java["entries"]), samples=len(java["entities"]),
                      compared_ticks=shaped.get("ticks", 0), compared_entries=shaped.get("entries", 0),
                      compared_samples=shaped.get("samples", 0))
        totals.update(row)
        groups.setdefault(f"{mode}_{hold}", Counter()).update(row)
    return dict(server_sha256=vanilla.DIGEST, driver_sha256=DRIVER, totals=totals, groups=groups,
                results=results, reload=False, complete_door=False)


def evidence():
    yield "results.json"
    for args in cases():
        name = build(*args)["id"]+".json"
        for folder in ("fixtures", "direct", "prediction", "vanilla", "coverage", "engine"):
            yield folder+"/"+name


def pack(run, path, members=evidence):
    hashes = {}
    with ZipFile(path, "x", compression=ZIP_DEFLATED, compresslevel=6) as z:
        for name in members():
            data = (run/name).read_bytes()
            hashes[name] = sha256(data).hexdigest()
            z.writestr(name, data)
        z.writestr("sha256.json", json.dumps(hashes, sort_keys=True, indent=2)+"\n")


def restore(run, archive, rerun, members=evidence):
    names = set(members())
    with ZipFile(archive) as z:
        hashes = json.loads(z.read("sha256.json"))
        require(set(z.namelist()) == names | {"sha256.json"} and len(z.namelist()) == len(names)+1
                and set(hashes) == names, "Wrong archive contents")
        for name in names:
            data = z.read(name)
            require(sha256(data).hexdigest() == hashes[name], f"Changed {name}")
            folder = name.split("/")[0]
            if folder in ("fixtures", "prediction", "direct"):
                require(data == (run/name).read_bytes(), f"Changed fixture {name}")
            if folder == "vanilla" or (not rerun and folder in ("engine", "coverage")):
                (run/folder).mkdir(exist_ok=True)
                (run/name).write_bytes(data)
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--replay", type=Path)
    src.add_argument("--live", action="store_true")
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--engine", type=Path, help="prebuilt research/cart executable")
    parser.add_argument("--simulate", action="store_true")
    args = parser.parse_args()
    run = args.run.resolve()
    require(not run.exists(), "Provide a new directory")
    prepare(run)
    rerun = args.live or args.simulate or args.engine is not None
    hashes = restore(run, args.replay, rerun) if args.replay else None
    if rerun:
        simulate(run, args.engine)
    if args.live:
        capture(run)
    outcome = analyze(run)
    dump(run/"results.json", outcome)
    if hashes:
        for name in evidence():
            require(digest(run/name) == hashes[name], f"Different {name}")
    if args.archive:
        pack(run, args.archive)
    print(json.dumps(outcome["totals"], indent=2))


if __name__ == "__main__":
    main()
