"""Check the solid 2×2 controls against the same offsets, walkway and timing contract."""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import controls as c
from reload import digest, dump, read, require

ROOT = c.ROOT
INPUTS = ROOT / "records/redstonepedia"
SOURCE = "f8d25bac65ec47269c08a89502893c0622e4b7a1839c12a28a9d6ac953c40fe1"
ARCHIVES = {
    "classic": "classic-build",
    "scaffold": "door-scaffold",
    "floor": "floor-build",
}


def constructed(label):
    """First closed state reached using normal item actions, before the first off click."""
    with ZipFile(ROOT / "evidence" / (ARCHIVES[label] + ".zip")) as src:
        name = "door_2x2_0@r0"
        hashes = json.loads(src.read("sha256.json"))

        def checked(file):
            content = src.read(file)
            require(
                sha256(content).hexdigest() == hashes[file],
                f"Damaged build evidence {file}",
            )
            return json.loads(content)

        rows = checked("results.json")
        require(
            len(rows) == 16 and all(r["status"] == "valid_for_test" for r in rows),
            "Placement failed",
        )
        fixture = checked("fixtures/" + name + ".json")
        clicks = [s["tick"] for s in fixture["stimuli"] if s["action"] == "use"]
        require(len(clicks) == 24, "Expected twelve physical cycles")
        trace = checked("vanilla/" + name + ".json")
        world = {tuple(b[:3]): b[3] for b in trace["initial"]}
        for e in trace["entries"]:
            if e["tick"] >= clicks[1]:
                break
            if e["kind"] == "set":
                p = tuple(e["pos"])
                if e["state"] == c.AIR:
                    world.pop(p, None)
                else:
                    world[p] = e["state"]
        base = int(label != "floor")
        require(min(y for _, y, _ in world) == base, "Foundation mismatch")
        return sorted([x, y - base, z, state] for (x, y, z), state in world.items())


def prepare(out):
    source = INPUTS / "24/source.txt"
    require(digest(source) == SOURCE, "Unreviewed classic6 source")
    require(
        digest(INPUTS / "offsets.json")
        == "35012688e5f181c7a6e0d37a28dd161505459faaac0ffb48366e2d9290b00920",
        "Offsets changed",
    )
    original = c.convert(source.read_text())
    layout = original["layout"]
    raw = sorted(
        [x, y, 0, layout["palette"][s]]
        for y, (layer,) in enumerate(layout["layers"])
        for x, s in enumerate(layer)
    )
    cases = {}
    out.mkdir(parents=True)
    for label in ARCHIVES:
        floor = int(label == "floor")
        rest = constructed(label)
        blocks = raw if label == "classic" else rest
        height = 4 + floor
        ports = dict(
            side=2,
            door=[2, floor, 0],
            lever=[5 if label == "classic" else 0, height - 1, 0],
            expected_rest=rest,
            door_state="minecraft:"
            + ("smooth_stone" if label == "scaffold" else "stone"),
        )
        if label == "classic":
            require(
                all(
                    ports[k] == original["ports"][k]
                    for k in ("door", "lever", "door_state")
                ),
                "Port mismatch",
            )
            require(
                len(rest) == len(raw)
                and all(
                    a == b
                    or (
                        a[:3] == b[:3]
                        and a[3].startswith("minecraft:redstone_wire[")
                        and a[3].replace("power=0", f"power={11 + a[0]}") == b[3]
                    )
                    for a, b in zip(raw, rest)
                ),
                "Construction differs from source beyond expected wire power",
            )
        expected = dict(
            dimensions=[6, height, 1],
            volume=6 * height,
            placed=6 * height - 4,
            opening_gt=1,
            closing_gt=3,
        )
        for i, (x, y, z) in enumerate(read(INPUTS / "offsets.json")):
            name = f"ctrl{label}_{i:02}"
            key = name + "@r0"
            fixture = dict(
                format=1,
                id=key,
                name=name,
                transform="r0",
                levels=c.STAGES,
                size=expected["dimensions"],
                origin=[x - 2, y - floor, z],
                margin=5,
                ticks=2400,
                blocks=blocks,
                stimuli=[],
                lever=ports["lever"],
            )
            dump(out / (key + ".json"), fixture)
            cases[key] = label, fixture, ports, expected
    return cases


def probe():
    # Keep the audited 3×3 driver unchanged for byte-identical replay of earlier archives.
    java = (c.HERE / "ControlProbe.java.in").read_text()
    old = "for (var p : BlockPos.betweenClosed(origin.offset(2,3,-3),origin.offset(4,5,3)))"
    require(java.count(old) == 1, "Unknown Java probe")
    return java.replace(
        old,
        """int y0 = lever.getY() - origin.getY() - 3;
        for (var p : BlockPos.betweenClosed(origin.offset(2,y0,-3),origin.offset(3,y0+1,3)))""",
    )


def analyze(run, cases):
    report = c.analyze(run, cases, ARCHIVES)
    report.update(
        classification="classic6 raw input and two closed states from item placement, fixed orientation",
        probe_sha256=sha256(probe().encode()).hexdigest(),
    )
    for key, (label, fixture, ports, _) in cases.items():
        row = report["results"][key]
        if "java" not in row:
            continue
        trace = read(run / "vanilla" / (key + ".json"))
        door = ports["door"].copy()
        door[2] += 1
        shifted = dict(ports, door=door)
        initial = {tuple(b[:3]): b[3] for b in trace["initial"]}
        wrong = c.geometry(shifted)[0]
        row["shifted_rejected"] = (
            all(p not in initial for p in wrong)
            and not c.measure(trace, read(run / "timed" / (key + ".json")), shifted)[
                "endpoints_ok"
            ]
        )
        row["rest_reached"] = sorted(trace["initial"]) == ports["expected_rest"]
        row["fixed_floor"] = label != "floor" or not any(
            e["kind"] == "set" and e["pos"][1] == 0 for e in trace["entries"]
        )
    for label, summary in report["summary"].items():
        rows = [r for r in report["results"].values() if r.get("label") == label]
        if not rows:
            continue
        edges = [e for r in rows for e in r["java"]["edges"]]
        for field in ("stable_gt", "duration"):
            summary["worst_" + field] = [
                max(e[field] or -1 for e in edges[i::2]) for i in (0, 1)
            ]
        summary["shifted_rejected"] = sum(r["shifted_rejected"] for r in rows)
        summary["complete"] &= (
            summary["worst_stable_gt"] == [1, 3]
            and all(
                r["rest_reached"]
                and r["shifted_rejected"]
                and r["fixed_floor"]
                and r["java"]["native_air_equivalent"]
                and r["java"]["with_lever"] == r["java"]["dimensions"]
                for r in rows
            )
            and (label != "floor" or summary["axial_frame_checks"] == 32)
        )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    run = args.run.resolve()
    require(not run.exists(), "Expected a fresh output directory")
    cases = prepare(run / "fixtures")
    previous = None
    if args.replay:
        previous = c.restore(args.replay, run, cases)
    else:
        require(c.capture(run, probe()) == 0, f"Review {run / 'capture.log'}")
    c.timed(run, run / "timed")
    subprocess.run(
        [
            "cargo",
            "run",
            "--release",
            "--locked",
            "-j1",
            "--example",
            "control_trace",
            "--",
            run / "timed",
            run / "engine",
        ],
        cwd=ROOT,
        check=True,
    )
    report = analyze(run, cases)
    dump(run / "results.json", report)
    print(json.dumps(report["summary"], indent=2))
    if args.archive:
        c.pack(run, args.archive, report)
    require(
        all(s["complete"] for s in report["summary"].values()),
        "Incomplete or differing controls",
    )
    if previous:
        require(previous == report, "Replay differs")


if __name__ == "__main__":
    main()
