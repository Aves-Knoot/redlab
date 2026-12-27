"""Pack and independently replay the finite 2×3 composition experiment."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
PAIRS = ROOT / "research/paired"
ARCHIVE = ROOT / "evidence/paired-composition.zip"
SIDES = ("left", "right", "joined", "repair")
RUNS = [(s, i) for s in SIDES for i in (8, 12)]
ORIGINS = [[0, 100, 0], [15, 100, -1]]
TURNS = [f"{m}r{r}" for m in ("", "m") for r in (0, 90, 180, 270)]
AIR = "minecraft:air"


def digest(data):
    return sha256(data).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def dumps(obj):
    return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()


def pack(folder, output):
    """Save the exact trace bytes, sharing repeated event arrays across captures."""
    files, traces = {}, {}
    with ZipFile(output, "x") as z:
        def add(key, data):
            require(key not in files and b"/Users/" not in data, key)
            files[key] = digest(data)
            z.writestr(ZipInfo(key), data, compress_type=ZIP_DEFLATED)

        for side, interval in RUNS:
            run = f"{side}-{interval}"
            base = folder / run
            for name in ("protocol.json", "results.json", "build.schem"):
                add(f"{run}/{name}", (base / name).read_bytes())
            keep = ("agent patched:", "Minecraft ", "entries by ", "captured ")
            log = (base / "capture.log").read_text().splitlines()
            summary = [line for line in log if line.startswith(keep)]
            require("Minecraft 26.3" in summary and "captured 16 of 16 fixture(s)" in summary, run)
            add(f"{run}/capture-summary.txt", ("\n".join(summary) + "\n").encode())
            for idx in range(2):
                for transform in TURNS:
                    name = f"paired_{side}_{interval}_{idx}@{transform}.json"
                    add(f"fixtures/{name}", (base / "fixtures" / name).read_bytes())
                    for source in ("engine", "vanilla"):
                        key = f"{source}/{name}"
                        raw = (base / key).read_bytes()
                        head, sep, tail = raw.partition(b'"entries":')
                        events, end, suffix = tail.rpartition(b"]")
                        require(sep and end and suffix in (b"}", b"}\n"), key)
                        body = events + end
                        ref = f"events/{digest(body)}.json"
                        if ref not in files:
                            add(ref, body)
                        traces[key] = dict(prefix=(head + sep).decode(), body=ref,
                                           suffix=suffix.decode(), sha256=digest(raw))
        add("traces.json", dumps(traces))
        z.writestr(ZipInfo("sha256.json"), dumps(files), compress_type=ZIP_DEFLATED)


def restore(bundle, spec):
    body = bundle.read(spec["body"])
    raw = spec["prefix"].encode() + body + spec["suffix"].encode()
    require(digest(raw) == spec["sha256"], "Reconstructed trace checksum mismatch")
    return raw


def position(pos, transform):
    x, y, z = pos
    require(z == 0, "unexpected depth")
    if transform.startswith("m"):
        x = 5 - x
    return {"r0": (x, y, 0), "r90": (0, y, x), "r180": (5-x, y, 0),
            "r270": (0, y, 5-x)}[transform.removeprefix("m")]


def state(raw, transform):
    directions = ["north", "east", "south", "west"]
    quarter = int(transform.split("r")[1]) // 90

    def rotate(s):
        if s not in directions:
            return s
        i = directions.index(s)
        return directions[(quarter + (-i if transform.startswith("m") else i)) % 4]

    name, _, props = raw.removeprefix("minecraft:").partition("[")
    attrs = [pair.split("=") for pair in props.rstrip("]").split(",") if pair]
    return ("minecraft:" + name, {rotate(k): rotate(v) for k, v in attrs})


def baseline(layout, transform):
    return {position([x, y, 0], transform): state(layout["palette"][c], transform)
            for y, (line,) in enumerate(layout["layers"]) for x, c in enumerate(line) if c != "."}


def score(trace, fixture, layout, protocol, side, transform):
    """Replay all protocol checks plus independent whole-grid and aperture measurements."""
    interval = protocol["interval"]
    shape = fixture["size"]
    start = {tuple(b[:3]): b[3] for b in trace["initial"]}
    base = {position((x, 0, 0), transform): "minecraft:stone" for x in range(6)}
    require(start == base and sorted(fixture["blocks"]) == sorted(trace["initial"]), "wrong base")
    expected = baseline(layout, transform)
    area = {position((x, y, 0), transform) for x in range(6) for y in range(6)}
    lever = position((2, 5, 0), transform)
    clicks = [(45 + n * interval, list(lever)) for n in range(24)]
    stimuli = fixture["stimuli"]
    require([(s["tick"], s["pos"]) for s in stimuli if s["action"] == "use"] == clicks,
            "wrong input schedule")
    placements = [s for s in stimuli if s["action"] == "place" and 0 < s["tick"] <= 44]
    require(len(placements) == len(expected)-6 and len(stimuli) == len(placements)+24,
            "unaccounted construction step")
    air = state("air", transform)
    checks = defaultdict(list)
    for tick, pos, raw in protocol["before"]:
        checks[tick].append((position(pos, transform), state(raw, transform)))
    for pos in sorted(area):
        checks[44].append((pos, expected.get(pos, air)))
    for n in range(24):
        for offset, pos, raw in protocol["off" if n % 2 else "on"]:
            checks[44+n*interval+offset].append((position(pos, transform), state(raw, transform)))

    grid = start.copy()
    writes = defaultdict(list)
    extent = set(grid)
    previous = 0
    for event in trace["entries"]:
        tick = event["tick"]
        require(previous <= tick <= trace["ticks"] and tick > 0, "non-monotone trace")
        previous = tick
        if event["kind"] == "set":
            writes[tick].append((tuple(event["pos"]), event["state"]))
    cols = [2] if side == "left" else [3] if side == "right" else [2, 3]
    payload = {position((x, y, 0), transform): "minecraft:" + (
        "smooth_stone" if y != 2 else "honey_block" if side == "repair" and x == 3 else "slime_block")
        for x in cols for y in (1, 2, 3)}
    aperture = {position((x, y, 0), transform) for x in (2, 3) for y in (1, 2, 3)}
    matched = total = 0
    first = None
    metrics = Counter()
    for tick in range(1, trace["ticks"]+1):
        for pos, raw in writes[tick]:
            if raw == AIR:
                grid.pop(pos, None)
            else:
                grid[pos] = raw
                extent.add(pos)
        for pos, (block, props) in checks[tick]:
            got = grid.get(pos, AIR)
            actual, attrs = state(got, "r0")
            total += 1
            if block == actual and props.items() <= attrs.items():
                matched += 1
            elif first is None:
                want = block
                if props:
                    want += "[" + ",".join(f"{k}={v}" for k, v in sorted(props.items())) + "]"
                first = f"tick {tick}, {list(pos)}: expected {want}, got {got}"
        if tick == 44:
            require({p: state(s, "r0") for p, s in grid.items()} == expected, "construction")
            initial_open = grid.copy()
        if tick <= 44:
            continue
        n, delay = divmod(tick-45, interval)
        opening = bool(n % 2)
        if delay == 0:
            hold = None
            require((lever, initial_open[lever].replace("powered=false", "powered=" +
                     ("false" if opening else "true"))) in writes[tick], "lever did not toggle")
        cells = {p: grid[p] for p in aperture if p in grid}
        if cells != ({} if opening else payload):
            hold = None
        elif hold is None:
            hold = delay+1
        if delay == interval-1:
            phase = "open" if opening else "close"
            metrics[f"{phase}_hold_{hold or 'failed'}"] += 1
            if opening:
                metrics["exact_resets"] += int(grid == initial_open)
                metrics[f"remaining_{len(cells)}"] += 1
    require(extent <= area, "non-air out of bounds")
    swept = [max(c)-min(c)+1 for c in zip(*extent)]
    require(swept == shape, "swept box discrepancy")
    return dict(total=total, matched=matched, first_failure=first), metrics


def replay(path):
    pilots = json.loads((PAIRS / "matrix.json").read_bytes())
    by_name = {r["trial"]: r for r in pilots}
    require(len(pilots) == len(by_name) == 128, "pilot coverage")
    summary = {}
    with ZipFile(path) as bundle:
        hashes = json.loads(bundle.read("sha256.json"))
        require(sorted(bundle.namelist()) == sorted([*hashes, "sha256.json"]), "archive inventory")
        for key, value in hashes.items():
            require(digest(bundle.read(key)) == value, key)
        traces = json.loads(bundle.read("traces.json"))
        for side, interval in RUNS:
            run = f"{side}-{interval}"
            layout = json.loads((PAIRS / f"{side}.json").read_bytes())
            protocol = json.loads(bundle.read(f"{run}/protocol.json"))
            require(protocol == json.loads((PAIRS / f"{run}.json").read_bytes()), run)
            require(protocol["construct"] and not protocol["scaffold"] and
                    protocol["warmup"] == 44 and protocol["interval"] == interval and
                    protocol["cycles"] == 12 and protocol["inputs"] == [[2, 5, 0]], run)
            rows = json.loads(bundle.read(f"{run}/results.json"))
            require(len(rows) == 16, run)
            expected = {f"paired_{side}_{interval}_{i}@{t}": (origin, t)
                        for i, origin in enumerate(ORIGINS) for t in TURNS}
            counts = Counter()
            for row in rows:
                name = row["fixture"]
                origin, turn = expected.pop(name)
                predicted = by_name.pop(name)
                f = json.loads(bundle.read(f"fixtures/{name}.json"))
                real, sim = [json.loads(restore(bundle, traces.pop(f"{source}/{name}.json")))
                             for source in ("vanilla", "engine")]
                require(real["source"] == "vanilla" and sim["source"].startswith("tickwright ")
                        and real["mc_version"] == sim["mc_version"] == "26.3"
                        and not real.get("unsupported") and not sim.get("unsupported"), name)
                require(real["origin"] == sim["origin"] == row["origin"] == origin
                        == f["origin"] == predicted["origin"] and f["transform"] == turn
                        and real["fixture"] == sim["fixture"] == f["id"] == name
                        and real["ticks"] == sim["ticks"] == f["ticks"] == 44+24*interval
                        and real["levels"] == sim["levels"] == ["state", "phase", "order"], name)
                require(sorted(real["initial"]) == sorted(sim["initial"])
                        and real["entries"] == sim["entries"] and row["divergence"] is None, name)
                require(f["size"] == predicted["swept"], name)
                got, metrics = score(real, f, layout, protocol, side, turn)
                require(got == row["vanilla"] == row["engine"] == dict(
                    first_failure=predicted["failure"], matched=predicted["matched"],
                    total=predicted["total"]), f"{name} {got}")
                failed = got["matched"] != got["total"]
                require(failed == (side == "joined") and row["status"] ==
                        ("invalid" if failed else "valid_for_test"), name)
                target = (dict(close_hold_3=12, open_hold_failed=12, remaining_3=12, exact_resets=0)
                          if failed else dict(close_hold_3=12, open_hold_1=12, remaining_0=12,
                                              exact_resets=12))
                require(dict(metrics) == target, f"{name} endpoint mismatch {metrics}")
                counts.update(metrics)
                counts.update(cases=1, passed=int(not failed), events=len(real["entries"]),
                              matched=got["matched"], checks=got["total"])
            require(not expected, "missing trials")
            summary[run] = dict(counts)
        require(not traces and not by_name, "unmatched traces")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, help="new capture folder with left-8, left-12, etc.")
    parser.add_argument("--archive", type=Path, default=ARCHIVE, help="ZIP to audit or create")
    parser.add_argument("--trace", help="emit a single trace, e.g. vanilla/paired_joined_8_0@r0.json")
    args = parser.parse_args()
    if args.pack:
        pack(args.pack, args.archive)
    if args.trace:
        with ZipFile(args.archive) as archive:
            info = json.loads(archive.read("traces.json"))[args.trace]
            print(restore(archive, info).decode(), end="")
    else:
        print(dumps(replay(args.archive)).decode(), end="")
