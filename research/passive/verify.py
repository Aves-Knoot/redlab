"""Capture or replay external-control experiments on the exchange and opposed stacks."""

import argparse
from functools import partial as bind
from itertools import product
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "drives"))
import single  # noqa: E402
import linked  # noqa: E402
import opposed  # noqa: E402
import handoff  # noqa: E402
import edge  # noqa: E402
import coupled  # noqa: E402
from rig import c, ORIGINS, BINARY, monitor, require, PANEL, RING  # noqa: E402

sys.path.insert(0, str(HERE.parent / "through"))


def through_tests():
    import through

    return through


DRIVE = json.loads((HERE / "drive.json").read_bytes())
REAR = {
    (6, 0): ((6, 1, 1), (5, 1, 1), "wall", "east"),
    (6, 5): ((6, 4, 1), (6, 3, 1), "floor", "east"),
    (5, 6): ((4, 6, 1), (5, 6, 1), "wall", "west"),
}
SHARED = (3, 6, 1)
STONE = "minecraft:stone"
AIR = "minecraft:air"


def lever(face, facing, active):
    return f"minecraft:lever[face={face},facing={facing},powered={str(active).lower()}]"


def build(site, h, late=None):
    d = DRIVE
    bank = late is not None
    g = {(x, y, 0): b for x, y, b in d["states"][0]}
    controls = {}
    g[6, 5, 0] = "minecraft:observer[facing=up,powered=false]"
    for (x, y), _, active in d["ports"]:
        mount = d["levers"].get(f"{x},{y}")
        if mount:
            q = (x, y, 0)
            face, side = (
                (mount, "east") if mount in ("floor", "ceiling") else ("wall", mount)
            )
        else:
            q, pad, face, side = REAR[x, y]
            g[pad] = "minecraft:glass"
        controls[x, y] = q
        g[q] = lever(face, side, active)
    if bank:
        for p in [(0, 0, 0), (0, 6, 0), (5, 6, 1)]:
            del g[p]
        # Choose the timing of the left bank or the last top piston for all five.
        for key in [(0, 1), (0, 5), (2, 6), (5, 6)]:
            del g[controls[key]]
            controls[key] = SHARED if key == ((5, 6) if late else (0, 5)) else None
        g[4, 6, 1] = STONE
        g[SHARED] = lever("wall", "west", True)
        g[1, 5, 0] = "minecraft:target[power=0]"
        for x, y in [(0, 4), (1, 5), (2, 6)]:
            east = "up" if x < 2 else "side"
            north = "side" if x == 1 else "none"
            g[x, y, 1] = (
                f"minecraft:redstone_wire[east={east},north={north},power={13 + x},south=none,west=side]"
            )
            g[x, y - 1, 1] = STONE
    blocks = sorted([*p, v] for p, v in g.items())
    events = []
    frames = []
    t = 1
    for _ in range(3):
        for i, (step, duration) in enumerate(
            zip(d["steps"], d["durations"], strict=True), 1
        ):
            for p, op in step:
                q = controls[tuple(p)]
                if q is None:
                    continue
                events.append(dict(tick=t, pos=list(q), action="use"))
                require(("powered=true" in g[q]) == (op == "-"), "switch polarity")
                if op == "!":
                    events.append(dict(tick=t + 1, pos=list(q), action="use"))
                else:
                    g[q] = (
                        g[q].split("powered=")[0]
                        + "powered="
                        + str(op == "+").lower()
                        + "]"
                    )
            t += h if duration == 8 else duration
            if i not in d["checkpoints"]:
                continue
            expected = {(x, y, 0): b for x, y, b in d["states"][i]}
            for p in (
                set(controls.values()) | {(6, 5, 0)} | {p for p in g if p[2] == 1}
            ) - {None}:
                expected[p] = g[p]
            if bank:
                for p in [(0, 0, 0), (0, 6, 0)]:
                    del expected[p]
                expected[1, 5, 0] = g[1, 5, 0]
                powered = "powered=true" in g[SHARED]
                template = {
                    (x, y, 0): b for x, y, b in d["states"][0 if powered else 15]
                }
                # Three west pistons and two top pistons now move together.
                for a in range(3):
                    for p in [(a, y, 0) for y in (2, 3, 4)] + [
                        (x, 6 - a, 0) for x in (3, 4)
                    ]:
                        if p in template:
                            expected[p] = template[p]
                        else:
                            expected.pop(p, None)
                if not powered:
                    for x in range(3):
                        p = x, x + 4, 1
                        expected[p] = g[p].replace(f"power={13 + x}", "power=0")
            frames.append((t - 1, i, expected))
    name = f"bank_{site}_{h}_{late}" if bank else f"passive_{site}_{h}"
    return dict(
        format=1,
        id=name + "@r0",
        name=name,
        transform="r0",
        levels=c.STAGES,
        size=[7, 7, 2],
        origin=ORIGINS[site],
        margin=3,
        settle=1,
        ticks=t - 1,
        blocks=blocks,
        stimuli=events,
    ), frames


def cases(mode):
    if mode in ("loft", "loft3"):
        import loft

        yield from loft.cases(lever, linked=mode == "loft3")
        return
    if mode in ("ferry", "ferry_auto"):
        import ferry

        yield from (
            ferry.automatic_cases(lever) if mode == "ferry_auto" else ferry.cases(lever)
        )
        return
    if mode == "arc":
        import arc

        yield from arc.cases(lever)
        return
    if mode in ("pitch", "pitchcontrol"):
        import pitch

        yield from (pitch.cases if mode == "pitch" else pitch.controls)(lever)
        return
    if mode == "echo":
        import cascade_search

        yield from cascade_search.cases(lever)
        return
    if mode in ("cascade", "twin"):
        import cascade

        yield from cascade.cases(lever, mode == "twin")
        return
    if mode == "glide":
        import glide

        yield from glide.cases(lever)
        return
    if mode == "pocket":
        import pocket

        yield from pocket.cases(lever)
        return
    if mode == "perimeter":
        import perimeter

        yield from perimeter.cases(lever)
        return
    if mode in ("crossfeed", "crossfeedsolid", "floorcopy", "roofcopy"):
        import crossfeed

        yield from crossfeed.cases(build, lever, mode)
        return
    if mode == "passage_noise":
        import sequencer

        yield from sequencer.disturbance(build, lever)
        return
    if mode == "passage":
        import sequencer

        yield from sequencer.passages(build, lever)
        return
    if mode == "sequencer":
        import sequencer

        yield from sequencer.cases(build, lever)
        return
    if mode == "branch":
        import branch

        yield from branch.cases(build, lever)
        return
    if mode == "triplet":
        import triplet

        yield from triplet.cases(build, lever)
        return
    if mode in ("outline", "burst"):
        import outline

        yield from outline.cases(build, lever, mode)
        return
    if mode == "riser":
        import riser

        yield from riser.cases(build, lever)
        return
    if mode == "valve":
        import valve

        yield from valve.cases(build, lever)
        return
    if mode == "shuttle":
        import shuttle

        yield from shuttle.cases(build, lever)
        return
    if mode in ("riser8", "riser8fast"):
        import riser8

        yield from riser8.cases(build, lever, mode)
        return
    if mode in ("release", "release24", "release_feed", "shared", "thin", "thin_core"):
        import release

        if mode in ("thin", "thin_core"):
            import thin

            yield from (thin.cropped if mode == "thin_core" else thin.cases)(
                build, lever
            )
        elif mode == "shared":
            import shared

            yield from shared.cases(build, lever)
        else:
            yield from release.cases(build, lever, mode)
        return
    if mode == "oneclose":
        import oneclose

        yield from oneclose.cases(build, lever)
        return
    if mode in ("crown", "crown7"):
        import crown

        yield from crown.cases(build, lever, mode)
        return
    if mode == "landing":
        import landing

        yield from landing.cases(build, lever)
        return
    if mode == "stagger":
        import stagger

        yield from stagger.cases(build, lever)
        return
    if mode == "flight":
        import flight

        yield from flight.cases(build, lever)
        return
    if mode == "interlock":
        import interlock

        yield from interlock.cases(build, lever)
        return
    if mode == "canopy":
        import canopy

        yield from canopy.cases(build, lever)
        return
    if mode == "roofline":
        import roofline

        yield from roofline.cases(build, lever)
        return
    if mode in ("corner", "cornerfast"):
        import corner

        yield from corner.cases(build, lever, mode == "cornerfast")
        return
    if mode == "stray":
        import listen

        yield from listen.stray_cases(lever)
        return
    if mode == "listen":
        import listen

        yield from listen.cases(lever)
        return
    if mode == "tandem":
        import tandem

        yield from tandem.cases(lever)
        return
    if mode == "cadence":
        import cadence

        yield from cadence.cases(lever)
        return
    if mode == "extract":
        import extract

        yield from extract.cases(lever)
        return
    if mode == "swap":
        import swap

        yield from swap.cases(lever)
        return
    if mode == "disturb":
        import disturb

        yield from disturb.cases(lever)
        return
    if mode == "forked":
        import forked

        yield from forked.cases(lever)
        return
    if mode == "wool":
        import wool

        yield from wool.cases(lever)
        return
    if mode == "returning":
        import returning

        yield from returning.cases(lever)
        return
    if mode == "partial":
        import partial

        yield from partial.cases(lever)
        return
    if mode == "coupled":
        yield from coupled.cases(lever)
        return
    if mode == "edge":
        yield from edge.cases(lever)
        return
    if mode in ("handoff", "six", "trim"):
        yield from handoff.cases(lever, mode != "handoff", mode == "trim")
        return
    if mode == "paired":
        for f, frames in cases("single"):
            yield single.pair(f, frames, 1)
        return
    if mode == "through":
        yield from through_tests().cases()
        return
    if mode == "single":
        for site, h in product(range(2), (7, 8, 11)):
            yield single.single(build, lever, site, h)
        return
    if mode == "linked":
        for site, h, delay in product(range(2), (7, 8, 11), (0, 1)):
            yield linked.link(build, site, h, delay)
        return
    if mode == "opposed":
        yield from opposed.cases()
        return
    bank = mode == "bank"
    for site, h, late in product(range(2), (7, 8, 11), range(2) if bank else [None]):
        yield build(site, h, late)


def observe(mode):
    if mode == "through":
        return through_tests().observe()
    if mode == "opposed":
        return opposed.observe()
    s = monitor()
    if mode == "pocket":
        return s
    if mode == "extract":
        require(s.count("} while (!idle());") == 1, "setup monitor")
        s = s.replace(
            "} while (!idle());", ' } while (wait < fixture.get("settle").getAsInt());'
        )
    for old, new in [
        ("origin.offset(x,y,2)", "origin.offset(x,y,0)"),
        ("row.add(2); row.add(mask);", "row.add(0); row.add(mask);"),
        (
            "origin.offset(2,2,-1),origin.offset(4,4,5)",
            "origin.offset(2,2,-3),origin.offset(4,4,3)",
        ),
    ]:
        require(s.count(old) == 1, "monitor drift")
        s = s.replace(old, new)
    if mode in (
        "handoff",
        "six",
        "trim",
        "edge",
        "coupled",
        "pitch",
        "pitchcontrol",
        "partial",
        "returning",
        "wool",
        "forked",
        "arc",
        "disturb",
        "swap",
        "extract",
        "cadence",
        "tandem",
        "listen",
        "stray",
    ):
        s = s.replace(
            "origin.offset(2,2,-3),origin.offset(4,4,3)",
            "origin.offset(1,3,-3),origin.offset(3,5,3)",
        )
    if mode in (
        "corner",
        "cornerfast",
        "roofline",
        "canopy",
        "interlock",
        "glide",
        "cascade",
        "twin",
        "echo",
        "riser",
    ):
        s = s.replace(
            "origin.offset(2,2,-3),origin.offset(4,4,3)",
            "origin.offset(2,3,-3),origin.offset(4,5,3)",
        )
    if mode in ("ferry", "ferry_auto"):
        for old, new in [
            (
                "origin.offset(2,2,-3),origin.offset(4,4,3)",
                "origin.offset(1,3,-2),origin.offset(3,5,4)",
            ),
            ("origin.offset(x,y,0)", "origin.offset(x,y,1)"),
            ("row.add(0); row.add(mask);", "row.add(1); row.add(mask);"),
        ]:
            require(s.count(old) == 1, "ferry monitor drift")
            s = s.replace(old, new)
    if mode in ("loft", "loft3"):
        for old, new in [
            (
                "origin.offset(2,2,-3),origin.offset(4,4,3)",
                "origin.offset(1,3,0),origin.offset(3,5,6)",
            ),
            ("origin.offset(x,y,0)", "origin.offset(x,y,3)"),
            ("row.add(0); row.add(mask);", "row.add(3); row.add(mask);"),
            ("origin.offset(width+1,10,2)", "origin.offset(width+1,10,8)"),
        ]:
            require(s.count(old) == 1, "loft monitor drift")
            s = s.replace(old, new)
    if mode in ("release", "release24", "release_feed", "shared", "thin", "thin_core"):
        depth = {"thin_core": 1, "thin": 3, "shared": 3, "release": 8}.get(mode, 4)
        start = -2 if mode == "thin_core" else 0
        end = (
            4 if mode == "thin_core" else 6 if mode in ("shared", "thin") else depth + 8
        )
        for old, new in [
            (
                "origin.offset(2,2,-3),origin.offset(4,4,3)",
                f"origin.offset(2,3,{start}),origin.offset(4,5,{end})",
            ),
            ("origin.offset(x,y,0)", f"origin.offset(x,y,{depth})"),
            ("row.add(0); row.add(mask);", f"row.add({depth}); row.add(mask);"),
            ("origin.offset(width+1,10,2)", f"origin.offset(width+1,10,{end + 2})"),
        ]:
            require(s.count(old) == 1, "release monitor drift")
            s = s.replace(old, new)
    if mode in ("landing", "crown", "crown7", "oneclose"):
        x = {"landing": 4, "crown": 3, "crown7": 2, "oneclose": 2}[mode]
        for old, new in [
            (
                "origin.offset(2,2,-3),origin.offset(4,4,3)",
                f"origin.offset({x},3,0),origin.offset({x + 2},5,6)",
            ),
            ("origin.offset(x,y,0)", "origin.offset(x,y,3)"),
            ("row.add(0); row.add(mask);", "row.add(3); row.add(mask);"),
            ("origin.offset(width+1,10,2)", "origin.offset(width+1,10,8)"),
        ]:
            require(s.count(old) == 1, "hall monitor drift")
            s = s.replace(old, new)
    if mode in ("riser8", "riser8fast"):
        s = s.replace(
            "origin.offset(2,2,-3),origin.offset(4,4,3)",
            "origin.offset(3,3,-3),origin.offset(5,5,3)",
        )
    if mode in ("flight", "stagger"):
        s = s.replace(
            "origin.offset(2,2,-3),origin.offset(4,4,3)",
            "origin.offset(4,3,-3),origin.offset(6,5,3)",
        )
    if mode in ("sequencer", "passage", "passage_noise"):
        s = s.replace("origin.offset(width+1,10,2)", "origin.offset(width+1,10,30)")
    if mode in ("triplet", "branch"):
        s = s.replace("origin.offset(width+1,10,2)", "origin.offset(width+1,10,7)")
    if mode in (
        "outline",
        "burst",
        "triplet",
        "branch",
        "sequencer",
        "passage",
        "passage_noise",
    ):
        s = s.replace(
            "origin.offset(2,2,-3),origin.offset(4,4,3)",
            "origin.offset(4,4,-3),origin.offset(6,6,3)",
        )
    if mode in ("passage", "passage_noise"):
        require(s.count("origin.offset(6,6,3)") == 1, "hallway bounds")
        s = s.replace("origin.offset(6,6,3)", "origin.offset(6,6,31)")
    return s


def score(
    f,
    frames,
    tr,
    *,
    floor_offset=None,
    x_offset=0,
    depth=0,
    panel=STONE,
    starts_open=False,
):
    require(
        "unsupported" not in tr
        and tr["fixture"] == f["id"]
        and tr["origin"] == f["origin"]
        and tr["ticks"] == f["ticks"],
        "trace identity",
    )
    require(sorted(tr["initial"]) == f["blocks"], "setup")
    grid = {tuple(p[:3]): p[3] for p in tr["initial"]}
    initial = grid.copy()
    split = f["size"][:2] == [6, 9] or (f["size"] == [7, 9, 1] and floor_offset is None)
    plane = 1 if split and f["size"][2] == 2 else depth
    opening = opposed.HOLE if split else PANEL
    rim = {(x - 1, y + 1) for x, y in RING} if split else RING
    rise = int(f["size"] == [7, 8, 1]) if floor_offset is None else floor_offset
    if rise or x_offset:
        opening = {(x + x_offset, y + rise) for x, y in PANEL}
        rim = {(x + x_offset, y + rise) for x, y in RING}
    if starts_open:
        require(
            [i for _, i, _ in frames] == [20, 15] * 3
            and all(target == initial for _, i, target in frames if i == 15),
            "open reset targets",
        )
    late = []
    it = iter(frames)
    frame = next(it)
    clicks = []
    uses = [(e["tick"], e["pos"]) for e in f["stimuli"]]
    writes = 0
    observer = []
    opens = []
    last = 0
    for e in tr["entries"] + [{"tick": f["ticks"] + 1, "kind": "end"}]:
        tick = e["tick"]
        require(last <= tick <= f["ticks"] + 1, "nonmonotone")
        last = tick
        while frame and tick > frame[0]:
            t, i, target = frame
            if target != grid:
                delta = [
                    p
                    for p in sorted(set(grid) | set(target))
                    if grid.get(p) != target.get(p)
                ]
                if split and i not in (15, 24):
                    late.append(t)
                else:
                    raise ValueError(f"{f['name']} stage {i} differs at {delta}")
            if i == 15:
                require(
                    all(p[:2] not in opening for p in grid)
                    and all(grid.get((*p, plane)) == panel for p in rim),
                    "aperture or rim",
                )
                opens.append(t)
            if i == (24 if split else 20):
                require(
                    (grid == frames[0][2] if starts_open else grid == initial)
                    and all(grid.get((*p, plane)) == panel for p in opening),
                    "reset",
                )
            frame = next(it, None)
        if e["kind"] == "set":
            p = tuple(e["pos"])
            require(
                all(0 <= a < b for a, b in zip(p, f["size"], strict=True)),
                "write outside box",
            )
            writes += 1
            if e["state"].startswith("minecraft:lever["):
                clicks.append((tick, list(p)))
            if p == (4 + x_offset, rise, depth) and "powered=true" in e["state"]:
                observer.append(tick)
            if e["state"] == AIR:
                grid.pop(p, None)
            else:
                grid[p] = e["state"]
    require(
        clicks == uses
        and len(opens) == 3
        and grid == initial
        and frame is None
        and (split or observer),
        "incomplete",
    )
    return dict(
        uses=len(uses),
        stages=len(frames),
        opens=opens,
        events=len(tr["entries"]),
        writes=writes,
        **({"late": late} if split else {"observer": observer}),
    )


def analyze(root, mode):
    grade = through_tests().score if mode == "through" else score
    if mode in ("riser8", "riser8fast"):
        import riser8

        grade = bind(riser8.grade, score=score)
    if mode in ("release", "release24", "release_feed", "shared", "thin", "thin_core"):
        import release

        grade = bind(release.grade, score=score)
    if mode in ("crown", "crown7"):
        import crown

        grade = bind(crown.grade, score=score)
    if mode == "landing":
        import landing

        grade = bind(landing.grade, score=score)
    if mode == "stagger":
        import stagger

        grade = bind(stagger.grade, score=score)
    if mode == "flight":
        import flight

        grade = bind(flight.grade, score=score)
    if mode in ("roofline", "canopy", "interlock"):
        grade = bind(score, floor_offset=1)
    if mode == "passage_noise":
        import sequencer

        grade = sequencer.grade_noise
    if mode in ("crossfeed", "crossfeedsolid", "floorcopy", "roofcopy", "valve"):
        grade = bind(score, floor_offset=0)
    if mode == "perimeter":
        import perimeter

        grade = perimeter.grade
    if mode == "pocket":
        import pocket

        grade = pocket.grade
    if mode in ("glide", "cascade", "twin", "echo"):
        import glide

        grade = glide.grade
    if mode == "passage":
        import sequencer

        grade = bind(sequencer.grade_passage, score=score)
    if mode == "sequencer":
        import sequencer

        grade = bind(sequencer.grade, score=score)
    if mode == "branch":
        import branch

        grade = bind(branch.grade, score=score)
    if mode == "triplet":
        import triplet

        grade = bind(triplet.grade, score=score)
    if mode in ("outline", "burst"):
        import outline

        grade = bind(outline.grade, score=score)
    if mode == "riser":
        import riser

        grade = bind(riser.grade, score=score)
    if mode == "pitch":
        import pitch

        grade = pitch.grade
    if mode in ("ferry", "ferry_auto"):
        import ferry

        grade = bind(ferry.grade, score=score)
    if mode in ("loft", "loft3"):
        import loft

        grade = bind(loft.grade, score=score)
    if mode == "arc":
        import arc

        grade = arc.grade
    report = {}
    for f, frames in cases(mode):
        name = f["id"] + ".json"
        require(f == c.read(root / "fixtures" / name), "fixture drift")
        java = c.read(root / "vanilla" / name)
        sim = c.read(root / "engine" / name)
        require(
            java["mc_version"] == "26.3"
            and java["source"] == "vanilla"
            and java["levels"] == c.STAGES,
            "capture identity",
        )
        probe = java["probe"]
        require(
            probe["settle"] == (f["settle"] if mode == "extract" else 1)
            and not probe["static_issues"]
            and len(probe["entities"]) == f["ticks"] + 1
            and not any(probe["entities"]),
            "invalid setup",
        )
        if mode == "extract":
            import extract

            report[f["name"]] = extract.compare(f, java, sim)
            continue
        if mode == "stray":
            import listen

            report[f["name"]] = listen.stray_score(f, java, sim)
            continue
        if mode == "disturb":
            import disturb

            report[f["name"]] = disturb.compare(f, java, sim)
            continue
        if mode == "forked":
            import forked

            report[f["name"]] = forked.compare(f, java, sim)
            continue
        if mode == "wool":
            import wool

            report[f["name"]] = wool.compare(f, java, sim)
            continue
        if mode in ("returning", "pitchcontrol"):
            import returning

            report[f["name"]] = returning.compare(f, java, sim)
            continue
        if mode == "partial":
            import partial

            report[f["name"]] = partial.compare(f, java, sim)
            continue
        require(
            java["entries"] == sim["entries"] and probe["powers"] == sim["powers"],
            "ordered trace or power mismatch",
        )
        if mode == "oneclose":
            import oneclose

            row = oneclose.grade(f, frames, java)
            require(row == oneclose.grade(f, frames, sim), "oneclose score")
            require(
                probe["walkable"][0]
                and all(
                    t in probe["flips"] and not probe["walkable"][t] for t in (48, 134)
                ),
                "collision",
            )
            report[f["name"]] = row
            continue
        row = grade(f, frames, java)
        require(row == grade(f, frames, sim), "score mismatch")
        if mode in ("ferry", "ferry_auto", "loft", "loft3"):
            require(
                len(probe["walkable"]) == f["ticks"] + 1
                and not probe["walkable"][0]
                and all(
                    probe["walkable"][t] == (stage == 15) for t, stage, _ in frames
                ),
                f"{mode} collision",
            )
        if mode == "passage_noise":
            require(f["ticks"] in probe["flips"], "unsettled disturbance")
            report[f["name"]] = row
            continue
        if mode in ("perimeter", "pitch", "arc"):
            require(
                not any(probe["walkable"])
                and len(probe["walkable"]) == f["ticks"] + 1
                and all(
                    t in probe["flips"]
                    for t in (
                        [end for end, _, _ in frames]
                        if mode == "arc"
                        else range(f["ticks"] // 6, f["ticks"] + 1, f["ticks"] // 6)
                    )
                ),
                "expected blocked passage and settled deadlines",
            )
            report[f["name"]] = row
            continue
        require(
            all(t in probe["flips"] or t in row.get("late", []) for t, _, _ in frames)
            and all(probe["walkable"][t] for t in row["opens"]),
            "unsettled or blocked",
        )
        if mode in (
            "riser8",
            "riser8fast",
            "crown",
            "crown7",
            "release",
            "release24",
            "release_feed",
            "shared",
            "thin",
            "thin_core",
        ):
            require(
                probe["walkable"][0]
                and all(probe["walkable"][t] == (i == 15) for t, i, _ in frames),
                "collision phase",
            )
        if mode == "cadence":
            import cadence

            row["lower_edges"] = cadence.edges(f, java)
        report[f["name"]] = row
    return report


def members(mode):
    return {
        f"{kind}/{f['id']}.json"
        for f, _ in cases(mode)
        for kind in ("fixtures", "vanilla")
    }


def save(root, mode, path, report):
    with ZipFile(path, "x", ZIP_DEFLATED, compresslevel=9) as z:
        hashes = {}
        for name in sorted(members(mode) | {"report.json"}):
            data = (
                json.dumps(report, indent=2).encode()
                if name == "report.json"
                else (root / name).read_bytes()
            )
            z.writestr(name, data)
            hashes[name] = sha256(data).hexdigest()
        z.writestr("sha256.json", json.dumps(hashes, sort_keys=True, indent=2))


def restore(root, mode, path):
    with ZipFile(path) as z:
        names = members(mode) | {"report.json"}
        require(
            set(z.namelist()) == names | {"sha256.json"}
            and len(z.namelist()) == len(names) + 1,
            "archive manifest",
        )
        limit = 40_000_000 if mode in ("sequencer", "passage") else 8_000_000
        # The release controller records about 11 MB per Java trace.
        trace_limit = (
            13_000_000
            if mode
            in ("release", "release24", "release_feed", "shared", "thin", "thin_core")
            else limit
        )
        require(
            all(
                i.file_size
                < (trace_limit if i.filename.startswith("vanilla/") else limit)
                for i in z.infolist()
            ),
            "oversized member",
        )
        hashes = json.loads(z.read("sha256.json"))
        require(set(hashes) == names, "manifest incomplete")
        (root / "vanilla").mkdir()
        for name in sorted(names):
            data = z.read(name)
            require(sha256(data).hexdigest() == hashes[name], "capture digest")
            if name.startswith("vanilla/"):
                (root / name).write_bytes(data)
            elif name.startswith("fixtures/"):
                require(data == (root / name).read_bytes(), "fixture changed")
        return json.loads(z.read("report.json"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "--mode",
        choices=[
            "live",
            "bank",
            "opposed",
            "linked",
            "single",
            "through",
            "paired",
            "corner",
            "cornerfast",
            "roofline",
            "canopy",
            "interlock",
            "flight",
            "stagger",
            "landing",
            "riser8",
            "riser8fast",
            "crown",
            "crown7",
            "oneclose",
            "release",
            "release24",
            "release_feed",
            "shared",
            "thin",
            "thin_core",
            "shuttle",
            "crossfeed",
            "crossfeedsolid",
            "floorcopy",
            "roofcopy",
            "valve",
            "riser",
            "outline",
            "burst",
            "triplet",
            "branch",
            "sequencer",
            "passage",
            "passage_noise",
            "perimeter",
            "pocket",
            "pitch",
            "pitchcontrol",
            "glide",
            "cascade",
            "twin",
            "echo",
            "handoff",
            "six",
            "trim",
            "edge",
            "coupled",
            "partial",
            "returning",
            "wool",
            "forked",
            "arc",
            "ferry",
            "ferry_auto",
            "loft",
            "loft3",
            "disturb",
            "swap",
            "extract",
            "cadence",
            "tandem",
            "listen",
            "stray",
        ],
        default="live",
    )
    g = parser.add_mutually_exclusive_group()
    g.add_argument("--replay", type=Path)
    g.add_argument("--archive", type=Path)
    args = parser.parse_args()
    root = args.out.resolve()
    (root / "fixtures").mkdir(parents=True)
    for f, _ in cases(args.mode):
        c.dump(root / "fixtures" / (f["id"] + ".json"), f)
    if args.replay:
        expected = restore(root, args.mode, args.replay)
    else:
        require(c.capture(root, observe(args.mode)) == 0, "capture failed")
    subprocess.run(
        [BINARY.with_name("control_trace"), root / "fixtures", root / "engine"],
        check=True,
    )
    report = analyze(root, args.mode)
    if args.replay:
        require(expected == report, "archived score changed")
    c.dump(root / "report.json", report)
    if args.archive:
        save(root, args.mode, args.archive, report)
    print(
        len(report),
        "cases,",
        sum(r.get("java", r)["events"] for r in report.values()),
        "events",
    )


if __name__ == "__main__":
    main()
