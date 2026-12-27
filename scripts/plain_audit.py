"""Audit the assembled plain-panel 3×3 directly from archived Java and Tickwright events."""
import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

BUILD = Path(__file__).resolve().parents[1] / "discoveries/plain-3x3"
ORIGINS = [[0, 100, 0], [15, 100, -1]]
TRANSFORMS = [mirror + rotation for mirror in ("", "m") for rotation in ("r0", "r90", "r180", "r270")]
WARM = 440
AIR = "minecraft:air"
STONE = "minecraft:stone"
LEVER = (5, 8, 2)
FACE = {(x, y, 3) for x in range(2, 5) for y in range(2, 5)}
APPROACH = {(x, y, z) for x, y, _ in FACE for z in (0, 1, 2, 4, 5, 6)}
SIDES = {(x, y, 3) for x in (1, 5) for y in range(2, 5)}
TOP = {(x, 5, 3) for x in range(2, 5)}
BOTTOM = {(x, 1, 3) for x in range(2, 5)}
RING = SIDES | TOP | BOTTOM
BACKING = {(x, y, 2): "minecraft:" + ("honey_block" if x == 2 else "slime_block")
           for x in range(2, 5) for y in (3, 4)}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def point(p, transform):
    """Convert layout to fixture coordinates, including the temporary foundation."""
    x, y, z = p
    if transform.startswith("m"):
        x = 6 - x
    x, z = {"r0": (x, z), "r90": (3-z, x), "r180": (6-x, 3-z),
            "r270": (z, 6-x)}[transform.removeprefix("m")]
    return x, y+1, z


def oriented(state, transform):
    def face(s):
        directions = ("north", "east", "south", "west")
        if s not in directions:
            return s
        i = directions.index(s)
        if transform.startswith("m"):
            i = -i
        return directions[(i + int(transform.split("r")[1])//90) % 4]
    block, sep, fields = state.partition("[")
    if not sep:
        return state
    pairs = (field.split("=") for field in fields[:-1].split(","))
    return block + "[" + ",".join(sorted(face(k) + "=" + face(v) for k, v in pairs)) + "]"


def candidate(build, protocol):
    interval = protocol["interval"]
    check(interval in (20, 28), "Unexpected cadence")
    saved = json.loads((build / f"interval-{interval}.json").read_bytes())
    saved.setdefault("before", [])
    check(protocol == saved, "Archive differs from the saved test")
    layout = json.loads((build / "layout.json").read_bytes())
    grid = {(x, y, z): layout["palette"][b] for y, layer in enumerate(layout["layers"])
            for z, row in enumerate(layer) for x, b in enumerate(row) if b != "."}
    check(len(grid) == 93 and not (FACE | APPROACH) & grid.keys(), "Bad baseline geometry")
    check(all(grid.get(p) == STONE for p in RING), "Incomplete initial frame")
    inventory = json.loads((build / "materials.json").read_bytes())
    items = Counter(s.partition("[")[0].replace("redstone_wire", "redstone") for s in grid.values())
    check(not inventory["unknown_blocks"] and items == {r["item"]: r["count"] for r in inventory["items"]},
          "Materials disagree with the layout")
    expected = dict(name=f"plain_three_{interval}", cycles=12, interval=interval, before=[],
                    warmup=WARM, construct=True, scaffold=True, inputs=[list(LEVER)],
                    on=[[t, list(p), "stone"] for t in (interval-1, interval) for p in sorted(FACE)]
                       + [[interval, list(LEVER), "lever[powered=true]"]],
                    off=[[interval, [x, y, z], grid.get((x, y, z), AIR)]
                         for y in range(9) for z in range(4) for x in range(7)])
    check(protocol == expected, "Unexpected aperture, reset or construction protocol")
    return grid


def setup(f, name, origin, transform, interval):
    size = [4, 10, 7] if transform.endswith(("90", "270")) else [7, 10, 4]
    check(f["id"] == name and f["name"] == name.split("@")[0] and f["format"] == 1
          and f["origin"] == origin and f["transform"] == transform and f["levels"] == ["state", "phase", "order"]
          and f["size"] == size and f["ticks"] == WARM + 24*interval and f["margin"] == 3,
          "Unexpected fixture metadata")
    check(set(f) == {"id", "format", "levels", "origin", "name", "transform", "size",
                     "margin", "ticks", "blocks", "stimuli"}, "Unexpected fixture inputs")
    base = {(x, 0, z): STONE for x in range(size[0]) for z in range(size[2])}
    check(sorted(f["blocks"]) == sorted([*p, s] for p, s in base.items()), "Unknown initial blocks")
    actions = f["stimuli"]
    check(Counter(a["action"] for a in actions[:-24]) == {"place": 180, "destroy": 115, "use": 2}
          and [a["tick"] for a in actions[:-24]] == list(range(1, 298)), "Unexpected build schedule")
    check(actions[-24:] == [dict(action="use", tick=WARM+1+i*interval, pos=list(point(LEVER, transform)))
                            for i in range(24)], "Wrong lever schedule")
    return base


def trace(data, source, f, base, warm=WARM):
    """Read bounded batches of compact JSON events and retain only the block writes."""
    tag = b',"entries":'
    split = data.index(tag)
    start = split + len(tag)
    end = len(data) - (2 if data.endswith(b"}\n") else 1)
    check(data[start:start+2] == b"[{" and data[end-2:end+1] == b"}]}", "Unexpected trace encoding")
    meta = json.loads(data[:split] + b"}")
    initial = meta.pop("initial")
    check(sorted(initial) == sorted([*p, s] for p, s in base.items()), "Unexpected initial grid")
    check(meta == dict(format=1, source=source, mc_version="26.3", fixture=f["id"],
                       origin=f["origin"], ticks=f["ticks"], levels=f["levels"]), "Wrong trace identity")
    index = start + 1
    previous = 0
    writes = []
    count = 0
    while index < end - 1:
        # Both pinned emitters start every event with the tick field. Split only between events.
        cut = data.find(b'},{"tick":', index + 65536)
        stop = cut + 1 if cut >= 0 else end - 1
        events = json.loads(b"[" + data[index:stop] + b"]")
        count += len(events)
        for e in events:
            t = e["tick"]
            check(1 <= t <= f["ticks"] and t >= previous, "Out-of-order event")
            previous = t
            if e["kind"] == "set":
                p = tuple(e["pos"])
                check(len(p) == 3 and all(0 <= x < n for x, n in zip(p, f["size"])),
                      f"Out-of-box write at {t}, {p}")
                check(t <= warm or p[1] > 0, "Temporary foundation reused")
                writes.append((t, p, e["state"], e["phase"]))
        index = stop + 1
    return count, sha256(memoryview(data)[start:end]).hexdigest(), writes


def replay(base, layout, transform, interval, writes):
    """Track all 63 passage cells and the 12 non-corner frame cells at every game tick."""
    def cells(points):
        return {point(p, transform) for p in points}

    aperture, rays, ring = map(cells, (FACE, APPROACH, RING))
    wall, ceiling, floor = map(cells, (SIDES, TOP, BOTTOM))
    backing = {point(p, transform): s for p, s in BACKING.items()}
    initial = {point(p, transform): oriented(s, transform) for p, s in layout.items()}
    lever = point(LEVER, transform)
    world = base.copy()
    index = 0
    clicks = []
    swept = set(initial)
    closed = None
    timings = Counter()
    for tick in range(1, WARM + 24*interval + 1):
        while index < len(writes) and writes[index][0] == tick:
            _, p, s, phase = writes[index]
            index += 1
            if s == AIR:
                world.pop(p, None)
            else:
                world[p] = s
                if tick > WARM:
                    swept.add(p)
            if tick > WARM and p == lever:
                check(phase == "input", "Uncommanded lever transition")
                clicks.append((tick, s))
        if tick == WARM:
            check(world == initial, "Construction differs from the candidate")
        if tick <= WARM:
            continue
        half, offset = divmod(tick - WARM - 1, interval)
        opening = half % 2 == 1
        if offset == 0:
            last_failure = {}
        if opening:
            checks = dict(aperture=aperture.isdisjoint(world),
                          walkway=rays.isdisjoint(world),
                          frame=all(world.get(p) == STONE for p in ring),
                          reset=world == initial)
        else:
            checks = dict(closure=all(world.get(p) == STONE for p in aperture))
        for key, ok in checks.items():
            if not ok:
                last_failure[key] = offset + 1
        if offset + 1 < interval:
            continue
        check(all(checks.values()), f"Unsettled edge at tick {tick}")
        for key in checks:
            timings[key, last_failure.get(key, 0) + 1] += 1
        if opening:
            continue
        check(len(world) == 100 and all(world.get(p) == STONE for p in wall)
              and ceiling.isdisjoint(world)
              and all(world.get(p) == "minecraft:piston_head[facing=up,short=false,type=sticky]"
                      for p in floor), "Bad closed frame")
        check({p: world[p] for p in rays & world.keys()} == backing, "Unexpected closed approach")
        if closed is None:
            closed = world.copy()
        check(world == closed, "Closed grid changed between cycles")
    off = initial[lever]
    check(clicks == [(WARM+1+i*interval, off if i % 2 else off.replace("false", "true"))
                     for i in range(24)], "Lever did not toggle as scheduled")
    check(timings == Counter({("aperture", 8): 12, ("walkway", 8): 12, ("frame", 10): 12,
                              ("reset", 10): 12, ("closure", 7): 12}), f"Timing changed {timings}")
    return len(swept), timings


def audit(path, build=BUILD):
    with ZipFile(path) as z:
        names = z.namelist()
        hashes = json.loads(z.read("sha256.json"))
        expected_files = {"protocol.json", "results.json", "build.schem"}
        check(len(set(names)) == len(names) and
              set(names) == set(hashes) | {"sha256.json", "capture-summary.txt"},
              "Invalid or duplicate archive members")

        def verified(name):
            data = z.read(name)
            check(sha256(data).hexdigest() == hashes[name], f"Hash mismatch for {name}")
            expected_files.add(name)
            return data

        schematic = verified("build.schem")
        check(schematic == (build / "build.schem").read_bytes(), "Different schematic")
        protocol = json.loads(verified("protocol.json"))
        layout = candidate(build, protocol)
        interval = protocol["interval"]
        rows = json.loads(verified("results.json"))
        pending = {(i, transform) for i in range(2) for transform in TRANSFORMS}
        totals = Counter()
        times = Counter()
        for row in rows:
            name = row["fixture"]
            origin = row["origin"]
            i = ORIGINS.index(origin)
            transform = name.split("@")[-1]
            check((i, transform) in pending and name == f"plain_three_{interval}_{i}@{transform}",
                  f"Unknown case {name}")
            pending.remove((i, transform))
            check(row["status"] == "valid_for_test" and row["divergence"] is None and
                  row["engine"] == row["vanilla"] == dict(first_failure=None, matched=3532, total=3532),
                  f"Bad protocol result {name}")
            f = json.loads(verified(f"fixtures/{name}.json"))
            base = setup(f, name, origin, transform, interval)
            pair = []
            for folder, source in (("vanilla", "vanilla"), ("engine", "tickwright 0.1.0")):
                try:
                    data = verified(f"{folder}/{name}.json")
                    count, events, writes = trace(data, source, f, base)
                    del data
                    swept, latencies = replay(base, layout, transform, interval, writes)
                    check(swept == 108, "Unexpected swept footprint")
                    pair.append((count, events, writes, latencies))
                except ValueError as e:
                    raise ValueError(f"{name}, {folder}, {e}") from e
            check(pair[0] == pair[1], f"Engine and Java differ for {name}")
            totals.update(cases=1, cycles=12, events=count, writes=len(writes), checks=3532)
            times.update(latencies)
        check(not pending and set(hashes) == expected_files, "Incomplete matrix or unverified members")
        capture = z.read("capture-summary.txt").decode().splitlines()
        check("Minecraft 26.3" in capture and "captured 16 of 16 fixture(s)" in capture,
              "Missing capture completion")
    return dict(interval=interval, build_sha256=sha256(schematic).hexdigest(),
                timing={k: {t: n} for (k, t), n in sorted(times.items())},
                open=len(layout), closed=100, swept=swept, **totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path, nargs="+")
    parser.add_argument("--build", type=Path, default=BUILD)
    args = parser.parse_args()
    reports = [audit(p, args.build) for p in args.archives]
    check(len(set(r["interval"] for r in reports)) == len(reports), "Repeated cadence")
    print(json.dumps(reports, indent=2))
