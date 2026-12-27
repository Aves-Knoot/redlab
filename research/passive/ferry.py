"""Move the fourth lower stone around the center using a side-driven piston."""

from itertools import product
import arc
import perimeter as p
from rig import ORIGINS, c, require
from triplet import GLASS

# All control coordinates except C are in the mechanism plane at Z=1.
CONTROLS = {
    "C": ((2, 2, 0), "floor", "east"),
    "L": ((1, 0, 1), "ceiling", "east"),
    "R": ((3, 0, 1), "ceiling", "east"),
    "A": ((0, 0, 1), "ceiling", "east"),
    "B": ((4, 0, 1), "wall", "west"),
}


def grid(lever, closed, panel):
    g = {
        (x, y, 1): s
        for (x, y, z), s in arc.grid(lever, closed, "pair", panel).items()
        if y >= 3 and (x, y) not in ((2, 4), (4, 3), (1, 3), (2, 3), (3, 3))
    }
    positions = [(x, 3 if closed else 2) for x in (1, 2, 3)]
    positions.append((2, 4) if closed else (4, 3))
    for x, y in positions:
        g[x, y, 1] = panel
    g[5, 2, 1] = "minecraft:piston[extended=false,facing=west]"
    g[0, 2, 1] = p.piston("east")
    for x in range(1, 5):
        g[x, 1, 1] = p.piston("up")
    g[2, 0, 1] = p.piston("up")
    g[2, 1, 0] = p.STONE
    g[0, 1, 1] = p.observer("down")
    g[5, 0, 1] = GLASS
    for pt, face, direction in CONTROLS.values():
        g[pt] = lever(face, direction, False)
    return g


def program(spacing, opening="C L R L R C A A R C C R C C b", closing="cl B B H cr"):
    # Lower-case letters release after one game tick. H inserts the original
    # upper closing sequence so the side piston pushes the loaded floor west.
    top, (end, total) = arc.program(())
    uses = [(tick, (x, y, 1)) for tick, (x, y, z) in top if tick <= end]
    t = end
    ends = []
    for phase in (opening, closing):
        for step in phase.split():
            if step == "H":
                uses.extend(
                    (tick - end + t, (x, y, 1)) for tick, (x, y, z) in top if tick > end
                )
                t += total - end
                continue
            for key in step:
                pt = CONTROLS[key.upper()][0]
                uses.append((t + 1, pt))
                if key.islower():
                    uses.append((t + 2, pt))
            t += spacing
        t += 16
        ends.append(t)
    uses.sort(key=lambda e: e[0])
    return uses, ends


def case(lever, site, panel, spacing, **kwargs):
    initial, opened = [grid(lever, b, panel) for b in (True, False)]
    uses, (end, total) = program(spacing, **kwargs)
    name = f"ferry_{site}_{panel[10:]}_{spacing}"
    frames = []
    events = []
    for i in range(3):
        base = i * total
        frames.extend([(base + end, 15, opened), (base + total, 24, initial)])
        events.extend(
            dict(pos=list(pt), tick=tick + base, action="use") for tick, pt in uses
        )
    return dict(
        format=1,
        id=name + "@r0",
        name=name,
        transform="r0",
        levels=c.STAGES,
        size=[6, 9, 2],
        origin=ORIGINS[site],
        margin=3,
        settle=1,
        ticks=total * 3,
        blocks=sorted([*k, s] for k, s in initial.items()),
        stimuli=events,
    ), frames


def automatic(lever, site, panel, spacing, receiver=p.observer("east")):
    # Pulse the first three floor pistons together. Keep the middle piston
    # extended during the second west lift so the rear cannot extend early.
    f, frames = case(lever, site, panel, spacing, opening="CLR LRC CL LC R C C R C C b")
    name = f["name"].replace("ferry_", "ferry_auto_")
    for _, _, g in frames:
        g[CONTROLS["A"][0]] = receiver
    f.update(
        name=name,
        id=name + "@r0",
        blocks=sorted([*k, s] for k, s in frames[-1][2].items()),
    )
    return f, frames


def automatic_cases(lever):
    for params in product(range(2), (p.STONE, p.QUARTZ), (6, 9)):
        yield automatic(lever, *params)


def cases(lever):
    for params in product(range(2), (p.STONE, p.QUARTZ), (4, 8)):
        yield case(lever, *params)


def grade(f, frames, tr, score):
    panel = p.QUARTZ if "quartz" in f["name"] else p.STONE
    row = score(f, frames, tr, panel=panel)
    auto = f["name"].startswith("ferry_auto_")
    require(not row["late"] and row["uses"] == (138 if auto else 132), "ferry program")
    require(
        [b[:3] for b in f["blocks"] if b[2] == 0] == [[2, 1, 0], [2, 2, 0]],
        "test controls",
    )
    starts = [0] + [t for t, _, _ in frames[:-1]]
    samples = []
    for i, (end, stage, _) in enumerate(frames):
        base = starts[i]
        changes = [
            e for e in tr["entries"] if e["kind"] == "set" and base < e["tick"] <= end
        ]

        def ticks(pt, state):
            return [
                e["tick"] - base
                for e in changes
                if e["pos"] == pt and e["state"] == state
            ]

        east = ticks([5, 2, 1], "minecraft:piston[extended=true,facing=west]")
        pulses = ticks([5, 3, 1], p.observer("up").replace("false", "true"))
        require(east and east == pulses, "side pulse")
        require(
            all(e["pos"][2] == 1 or e["pos"] == [2, 2, 0] for e in changes),
            "off-plane motion",
        )
        center = ticks([2, 4, 1], "minecraft:air" if stage == 15 else panel)
        require(center, "center movement")
        samples.append(dict(side=east, center=center, last=changes[-1]["tick"] - base))
    return row | dict(samples=samples)
