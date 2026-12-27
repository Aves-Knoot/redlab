"""Probe an unwired 7×7 motion sequence using twelve external test levers."""

import argparse
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

from probe import ROOT, BINARY, encode, advance

sys.path.insert(0, str(ROOT / "scripts"))
import controls as c
from reload import require

HERE = Path(__file__).resolve().parent
PANEL = set(product(range(2, 5), repeat=2))
RING = {
    (x + dx, y + dy) for x, y in PANEL for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))
} - PANEL
ORIGINS = [[0, 100, 0], [15, 100, -1]]


def build(d, site, delay, pulse, cycles=3):
    initial = {(x, y): b for x, y, b in d["initial"]}
    s = initial.copy()
    blocks = [(x, y, 2, b) for x, y, b in encode(s)]
    controls = sorted(set((x, y) for x, y, _ in d["plan"]))
    require(
        len(controls) == 12
        and d["size"] == [7, 7]
        and set(map(tuple, d["aperture"])) == PANEL,
        "unexpected geometry",
    )
    require(not PANEL.intersection(controls), "lever in passage")
    for x, y in controls:
        on = str(s.get((x, y), ".").isupper()).lower()
        blocks.extend(
            [
                (x, y, 1, "minecraft:lever[face=wall,facing=south,powered=" + on + "]"),
                (x, y, 0, "minecraft:stone"),
            ]
        )
    events, frames = [], []
    t = 1
    bounds = set(product(range(7), repeat=2))
    bank = d["outer"]
    plan = d["plan"]
    groups = (
        [sorted(plan[:bank], key=lambda p: -p[1])]
        + [[p] for p in plan[bank:-bank]]
        + [sorted(plan[-bank:], key=lambda p: p[1])]
    )
    for _ in range(cycles):
        for i, group in enumerate(groups):
            for x, y, op in group:
                events.append(dict(tick=t, pos=[x, y, 1], action="use"))
                if op == "!":
                    events.append(dict(tick=t + pulse, pos=[x, y, 1], action="use"))
                s = advance(s, (x, y, op), bounds)
                require(s is not None, "illegal transition")
            t += delay
            opened = i + bank == d["opened"]
            if opened:
                require(
                    PANEL.isdisjoint(s) and all(s.get(p) == "#" for p in RING),
                    "uncleared frame",
                )
            frames.append((t - 1, opened, {(x, y, 2): v for x, y, v in encode(s)}))
        require(
            s == initial and all(s.get(p) == "#" for p in PANEL), "incomplete reset"
        )
    name = f"exchange_{site}_{delay}_{pulse}"
    return dict(
        format=1,
        id=name + "@r0",
        name=name,
        transform="r0",
        levels=c.STAGES,
        size=[7, 7, 3],
        origin=ORIGINS[site],
        margin=3,
        settle=1,
        ticks=t - 1,
        blocks=sorted([list(row) for row in blocks]),
        stimuli=events,
    ), frames


def monitor():
    text = (ROOT / "scripts/ControlProbe.java.in").read_text()
    for a, b in [
        (
            'this.lever = origin.offset(pos(fixture.getAsJsonArray("lever")));',
            "this.lever = null;",
        ),
        (
            "origin.offset(2,3,-3),origin.offset(4,5,3)",
            "origin.offset(2,2,-1),origin.offset(4,4,5)",
        ),
        ("origin.offset(x,y,0)", "origin.offset(x,y,2)"),
        ("row.add(0); row.add(mask);", "row.add(2); row.add(mask);"),
        (
            "if (last == t-1) {\n            flips.add(t);\n            useBlock(lever);\n        }",
            "// Stimuli are the scheduled lever uses.",
        ),
        (
            'if (t-last > 400) throw new IllegalStateException("edge did not settle");\n        if (!idle()) return false;\n        last = t;',
            "if (idle()) flips.add(t);",
        ),
        ("return flips.size() == 6;", "return false;"),
    ]:
        require(text.count(a) == 1, "Java monitor patch mismatch")
        text = text.replace(a, b)
    return text


def cases():
    d = c.read(ROOT / "research/planar/exchange.json")
    for site, delay, pulse in product(range(2), (4, 6), (1, 2)):
        yield build(d, site, delay, pulse)


def generate(root):
    folder = root / "fixtures"
    folder.mkdir(parents=True)
    for f, _ in cases():
        c.dump(folder / (f["id"] + ".json"), f)


def score(f, frames, tr):
    require(sorted(tr["initial"]) == sorted(f["blocks"]), "unstable setup")
    require(
        all(
            tr[key] == value
            for key, value in (
                ("origin", f["origin"]),
                ("ticks", f["ticks"]),
                ("fixture", f["id"]),
            )
        ),
        "wrong trace",
    )
    initial = {tuple(row[:3]): row[3] for row in f["blocks"]}
    grid = initial.copy()
    toggles = {p: b for p, b in grid.items() if p[2] != 2}
    deadline = iter(frames)
    frame = next(deadline)
    writes = [e for e in tr["entries"] if e["kind"] == "set"]
    flips = [
        (e["tick"], e["pos"])
        for e in writes
        if e["state"].startswith("minecraft:lever[")
    ]
    require(
        flips == [(e["tick"], e["pos"]) for e in f["stimuli"]], "lever use mismatch"
    )
    cursor = 0
    misses = []
    settled = []
    opens = []
    for t in range(1, f["ticks"] + 1):
        while cursor < len(writes) and writes[cursor]["tick"] == t:
            e = writes[cursor]
            cursor += 1
            p = tuple(e["pos"])
            if e["state"] == "minecraft:air":
                grid.pop(p, None)
            else:
                require(
                    all(0 <= u < hi for u, hi in zip(p, f["size"], strict=True)),
                    "out of bounds",
                )
                grid[p] = e["state"]
        for e in f["stimuli"]:
            if e["tick"] == t:
                p = tuple(e["pos"])
                b = toggles[p]
                toggles[p] = (
                    b.replace("true", "false")
                    if "true" in b
                    else b.replace("false", "true")
                )
        if frame and frame[0] == t:
            _, opened, mechanics = frame
            if grid != mechanics | toggles:
                misses.append(t)
                require(
                    not opened and t % (f["ticks"] // 3) != 0, "door endpoint failure"
                )
            if opened:
                require(
                    not any(p[:2] in PANEL for p in grid)
                    and all(grid.get((*p, 2)) == "minecraft:stone" for p in RING),
                    "blocked",
                )
                opens.append(t)
            settled.append(t)
            frame = next(deadline, None)
    require(
        cursor == len(writes) and frame is None and grid == initial and len(opens) == 3,
        "incomplete trial",
    )
    return dict(
        status="late" if misses else "matched",
        late=misses,
        stages=len(settled),
        open_at=opens,
        events=len(tr["entries"]),
        writes=len(writes),
        uses=len(flips),
    )


def analyze(run):
    report = {}
    for f, frames in cases():
        filename = f["id"] + ".json"
        require(f == c.read(run / "fixtures" / filename), "fixture drift")
        server = c.read(run / "vanilla" / filename)
        engine = c.read(run / "engine" / filename)
        require(
            server["mc_version"] == "26.3"
            and server["source"] == "vanilla"
            and server["levels"] == c.STAGES,
            "unrecognized server",
        )
        probe = server["probe"]
        require(
            probe["settle"] == 1
            and not probe["static_issues"]
            and not any(probe["entities"])
            and len(probe["entities"]) == f["ticks"] + 1,
            "setup or entity issue",
        )
        require(
            server["entries"] == engine["entries"]
            and probe["powers"] == engine["powers"],
            "engine disagrees with Java",
        )
        row = score(f, frames, server)
        require(row == score(f, frames, engine), "stage score differs")
        require(all(probe["walkable"][t] for t in row["open_at"]), "collision")
        require(
            [t for t, _, _ in frames if t not in probe["flips"]] == row["late"],
            "settle mismatch",
        )
        report[f["name"]] = row
    return report


def store(root, path):
    with ZipFile(path, "x", ZIP_DEFLATED, compresslevel=9) as z:
        for name in ["report.json"] + [
            kind + "/" + f["id"] + ".json"
            for f, _ in cases()
            for kind in ("fixtures", "vanilla")
        ]:
            z.write(root / name, name)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--archive", type=Path)
    g.add_argument("--replay", type=Path)
    args = ap.parse_args()
    root = args.out.resolve()
    generate(root)
    names = ["vanilla/" + f["id"] + ".json" for f, _ in cases()]
    if args.replay:
        (root / "vanilla").mkdir()
        with ZipFile(args.replay) as z:
            for f, _ in cases():
                name = "fixtures/" + f["id"] + ".json"
                require(
                    z.getinfo(name).file_size < 100_000
                    and z.read(name) == (root / name).read_bytes(),
                    "fixture changed",
                )
            require(
                z.getinfo("report.json").file_size < 100_000
                and json.loads(z.read("report.json")) == c.read(HERE / "rig.json"),
                "report changed",
            )
            for name in names:
                require(z.getinfo(name).file_size < 16_000_000, "oversized trace")
                (root / name).write_bytes(z.read(name))
    else:
        require(c.capture(root, monitor()) == 0, "capture failed")
    subprocess.run(
        [BINARY.with_name("control_trace"), root / "fixtures", root / "engine"],
        check=True,
    )
    result = analyze(root)
    c.dump(root / "report.json", result)
    if args.archive:
        store(root, args.archive)
    print(json.dumps(result, indent=2))
    require(result == c.read(HERE / "rig.json"), "motion regression")


if __name__ == "__main__":
    main()
