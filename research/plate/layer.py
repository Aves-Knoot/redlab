"""Compare one-layer cart seating methods on a weighted plate. See docs/PLATE_LAYER.md."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

import plate
from plate import study, probe, digest, dump, read, require, vanilla, HERE, ROOT, DRIVER, FIRST


def cases():
    for rotation in range(4):
        for offset in range(2):
            for mode in ("bottom", "side"):
                for hold in (17, 23, 37):
                    yield mode, rotation, offset, hold
            for mode in ("none", "single", "plain", "load", "reverse", "fast"):
                yield mode, rotation, offset, 15 if mode == "fast" else 23


def build(mode, r, offset, hold):
    original = {"side": "both", "reverse": "swap", "load": "load"}.get(mode, "bottom")
    f = plate.build(original, r, offset, hold)
    name = f"layer_{mode}_{offset}_{hold}"
    f.update(id=name+"@"+f["transform"], name=name)
    steps = f["stimuli"]
    for s in steps:
        if 24 <= s["tick"] < FIRST:
            s["tick"] += 10
    guide = "rail" if mode == "plain" else "powered_rail"
    for i, x in enumerate((1, 0, 2)):
        if mode == "none" or (mode == "single" and x == 2):
            continue
        # Click an exposed edge, away from the stationary carts on the inside of the bends.
        a = (2, 8, 14)[x]
        hit = [[a, 16, 2], [14, 16, a], [16-a, 16, 14], [2, 16, 16-a]][r]
        steps.append(dict(tick=24+i, action="place", pos=plate.pos(x, 2, 0, r, mode == "load"),
                          item=guide, look=plate.DIRS[r], face="up", hit=hit, pitch=0, sneak=True))
        steps.append(dict(tick=30+(2 if x == 1 else x//2), action="destroy",
                          pos=plate.pos(x, 3, 0, r, mode == "load")))
    steps.sort(key=lambda s: s["tick"])
    return f


def prepare(run):
    for folder in ("fixtures", "direct", "prediction"):
        (run/folder).mkdir(parents=True)
    for args in cases():
        f = build(*args)
        name = f["id"]+".json"
        dump(run/"fixtures"/name, f)
        dump(run/"direct"/name, study.predict(f))
        dump(run/"prediction"/name, plate.predict(f, args[1]))


def observe(text):
    """Add six measured hitbox bounds, in local coordinates, to each entity row."""
    source = study.driver(text)
    old = 'o.add("motion", motion);'
    require(source.count(old) == 1, "Unknown snapshot method")
    return source.replace(old, old + """
            AABB bounds = e.getBoundingBox();
            JsonArray corners = new JsonArray();
            corners.add(bounds.minX - rec.origin.getX());
            corners.add(bounds.minY - rec.origin.getY());
            corners.add(bounds.minZ - rec.origin.getZ());
            corners.add(bounds.maxX - rec.origin.getX());
            corners.add(bounds.maxY - rec.origin.getY());
            corners.add(bounds.maxZ - rec.origin.getZ());
            o.add("aabb", corners);""")


def capture(run):
    os.environ["_JAVA_OPTIONS"] = "-XX:ActiveProcessorCount=1 -XX:+UseSerialGC"
    os.environ["CARGO_BUILD_JOBS"] = "1"
    agent, cp = vanilla.prepare(vanilla.CACHE)
    host = subprocess.check_output(["rustc", "-vV"], text=True).split("host: ")[1].split()[0]
    packages = json.loads(subprocess.check_output(
        ["cargo", "metadata", "--offline", "--locked", "--format-version", "1",
         "--filter-platform", host], cwd=ROOT))["packages"]
    engine = next(p for p in packages if p["name"] == "tickwright-engine")
    path = Path(engine["manifest_path"]).parents[2] / "harness/src/tickwright/harness/Capture.java"
    require(digest(path) == DRIVER, "Unknown driver")
    with TemporaryDirectory(dir=run) as temp:
        tmp = Path(temp)
        src = tmp/"Capture.java"
        src.write_text(observe(path.read_text()))
        subprocess.run(["javac", "-nowarn", "-cp", cp, "-d", tmp, src], cwd=tmp, check=True)
        with (run/"capture.log").open("w") as log:
            subprocess.run(["java", "-Xmx1400m", "-XX:TieredStopAtLevel=1", "-Djava.awt.headless=true",
                            f"-javaagent:{agent}", "-cp", str(tmp)+os.pathsep+cp,
                            "tickwright.harness.Capture", "--fixtures", run/"fixtures",
                            "--out", run/"vanilla", "--universe", tmp/"universe"],
                           cwd=tmp, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=480)
        total = len(list(cases()))
        require(f"captured {total} of {total} fixture(s)" in (run/"capture.log").read_text(),
                "Incomplete capture")


def seating(t, f, r):
    """Use the game's recorded hitboxes, never a fitted or rounded cart width."""
    cross = 0 if r % 2 else 2
    along = 2-cross
    layer = f["detector"][cross]
    samples = [e for e in t["entities"] if e["tick"] >= 36]
    first = {e["n"]: e["pos"] for e in samples if e["tick"] == 36}
    valid = len(samples) == 2*(f["ticks"]-35) and len(first) == 2
    low, high = float("inf"), float("-inf")
    y_min, y_max = low, high
    common = samples[0]["aabb"]
    for e in samples:
        b = e["aabb"]
        p = e["pos"]
        low, high = min(low, b[cross]-layer), max(high, b[cross+3]-layer)
        y_min, y_max = min(y_min, b[1]), max(y_max, b[4])
        valid &= 0 <= b[along] < b[along+3] <= 3 and 3 <= b[1] < b[4] <= 5
        valid &= abs(b[1]-p[1]) < 1e-9
        for k in (0, 1, 2):
            valid &= abs((b[k+3]-b[k])-(common[k+3]-common[k])) < 1e-9
        for k in (0, 2):
            valid &= b[k+3] > b[k] and abs((b[k+3]+b[k])/2-p[k]) < 1e-9
            valid &= e["motion"][k] == 0 and p[k] == first[e["n"]][k]
    return dict(within_layer=valid and low >= 0 and high <= 1, consistent=valid,
                interval=[low, high], vertical=[y_min, y_max], width=common[cross+3]-common[cross],
                samples=len(samples), centers=[first[n] for n in sorted(first)])


def dimensions(t, f, r, lever):
    """Compute occupied cells including transient writes and cart extents, in unrotated axes."""
    axis = 0 if r % 2 else 2
    plane = f["detector"][axis]
    occupied = {tuple(e[:3]) for e in t["initial"]}
    sweep = set()
    for e in t["entries"]:
        if e["kind"] != "set":
            continue
        p = tuple(e["pos"])
        if e["state"] == plate.AIR:
            occupied.discard(p)
        else:
            occupied.add(p)
        if e["tick"] >= FIRST:
            sweep.update(occupied)
    sweep.update(occupied)
    core = {p for p in sweep if p[axis] == plane and p != tuple(lever)}
    mins = [min(row["aabb"][k] for row in t["entities"] if row["tick"] >= FIRST-1) for k in (0, 1, 2)]
    maxs = [max(row["aabb"][k] for row in t["entities"] if row["tick"] >= FIRST-1) for k in (3, 4, 5)]

    def box(cells):
        return [max(max(p[k] for p in cells)+1, math.ceil(maxs[k]))
                - min(min(p[k] for p in cells), math.floor(mins[k])) for k in (2-axis, 1, axis)]

    return dict(core=box(core), with_input=box(core | {tuple(lever)}), complete=box(sweep))


def score(t, f, mode, rotation, hold, shaped=False):
    centered = {"none": (), "single": (0,)}.get(mode, (0, 1))
    result = plate.score(f, t, mode, rotation, hold, shaped, centered=centered, seat_tick=36)
    # Track attachments separately. The load and side actuator cross the core's plane.
    axis = 0 if rotation % 2 else 2
    layer = f["detector"][axis]
    lever = next(s["pos"] for s in f["stimuli"] if s["action"] == "use")
    result["lever_in_layer"] = lever[axis] == layer
    result["cart_centered"] = all(e["pos"][axis] == layer+0.5 for e in t["entities"] if e["tick"] >= 36)
    result["centered_sequence"] = result["accepted"] and result["cart_centered"]
    if t["source"] == "vanilla":
        result["bounds"] = seating(t, f, rotation)
        result["swept"] = dimensions(t, f, rotation, lever)
        result["core_pass"] = (result["centered_sequence"] and result["bounds"]["within_layer"]
                               and result["swept"]["core"] == [3, 4, 1])
        result["complete_in_plane"] = result["core_pass"] and result["swept"]["complete"][2] == 1
    return result


def compare(j, r, start):
    # Tickwright exports position, motion and event order. AABB is a separate Java observation.
    clean = dict(j)
    clean["entities"] = [{k: v for k, v in e.items() if k != "aabb"} for e in j["entities"]]
    return plate.compare(clean, r, start)


def analyze(run):
    counts = Counter()
    groups = {}
    results = {}
    for mode, r, offset, hold in cases():
        f = build(mode, r, offset, hold)
        name = f["id"]+".json"
        for folder, expected in (("fixtures", f), ("direct", study.predict(f)), ("prediction", plate.predict(f, r))):
            require(read(run/folder/name) == expected, f"Different inputs {name}")
        j = read(run/"vanilla"/name)
        require(j["source"] == "vanilla" and "signal" in j, "Missing Java observations")
        actual = score(j, f, mode, r, hold)
        row = dict(java=actual)
        for key, folder, start in (("direct", "coverage", 1), ("shaped", "engine", 24)):
            t = read(run/folder/name)
            if "unsupported" in t:
                row[key] = dict(unsupported=t["unsupported"], matched=False)
                continue
            require(t["source"].startswith("tickwright"), "Wrong backend")
            row[key] = {**score(t, f, mode, r, hold, start == 24), **compare(j, t, start)}
        results[f["id"]] = row
        engine = row["shaped"]
        stats = Counter(trials=1, sequences=int(actual["accepted"]), core=int(actual["core_pass"]),
                        complete=int(actual["complete_in_plane"]), contained=int(actual["bounds"]["within_layer"]),
                        java_ticks=j["ticks"], java_entries=len(j["entries"]), java_samples=len(j["entities"]),
                        bounds_tested=actual["bounds"]["samples"], unsupported_direct=int("unsupported" in row["direct"]),
                        unsupported_shaped=int("unsupported" in engine), matched=int(engine["matched"]),
                        simulated=int(engine.get("centered_sequence", False)), compared_ticks=engine.get("ticks", 0),
                        compared_entries=engine.get("entries", 0), compared_samples=engine.get("samples", 0))
        counts.update(stats)
        groups.setdefault(f"{mode}_{hold}", Counter()).update(stats)
    return dict(totals=counts, groups=groups, results=results, reload=False,
                server_sha256=vanilla.DIGEST, driver_sha256=DRIVER)


def evidence():
    yield "results.json"
    for args in cases():
        name = build(*args)["id"]+".json"
        for folder in ("fixtures", "direct", "prediction", "vanilla", "coverage", "engine"):
            yield folder+"/"+name


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run", type=Path)
    src = cli.add_mutually_exclusive_group(required=True)
    src.add_argument("--replay", type=Path)
    src.add_argument("--live", action="store_true")
    cli.add_argument("--archive", type=Path)
    cli.add_argument("--engine", type=Path, help="prebuilt research/cart executable")
    cli.add_argument("--simulate", action="store_true")
    args = cli.parse_args()
    run = args.run.resolve()
    require(not run.exists(), "Use a new directory")
    prepare(run)
    rerun = args.live or args.simulate or args.engine is not None
    hashes = plate.restore(run, args.replay, rerun, evidence) if args.replay else None
    if rerun:
        plate.simulate(run, args.engine)
    if args.live:
        capture(run)
    outcome = analyze(run)
    dump(run/"results.json", outcome)
    if hashes:
        for name in evidence():
            require(digest(run/name) == hashes[name], f"Different {name}")
    if args.archive:
        plate.pack(run, args.archive, evidence)
    print(json.dumps(outcome["totals"], indent=2))


if __name__ == "__main__":
    main()
