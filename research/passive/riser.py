"""Copy the floor lever to the ceiling through repeaters and a torch tower."""

from itertools import product
import perimeter as p
import valve
from crossfeed import A, F, clicks
from rig import c, ORIGINS, require

REPEATERS = (
    (2, 0, 1, "north"),
    (1, 0, 2, "east"),
    (1, 7, 2, "west"),
    (2, 7, 2, "west"),
    (3, 7, 1, "south"),
)
DELAYS = (3, 2, 2, 2, 2)
FLOOR = (2, 1, 0)
LAST = (3, 8, 1)
CLOSE = {A: [7], F: [2, 4, 6, 13, 16, 17]}


def opening(width):
    return {
        A: [8, 78, 128, 138, 144],
        F: [1, 3, 6, 7, 10, 11, 81, 103, 176, 176 + width],
    }


def tower(g, start, closed):
    x, y, z = start
    for dy in (0, 2, 4, 6):
        g[x, y + dy, z] = p.STONE
        lit = not closed if dy % 4 == 0 else closed
        g[x, y + dy + 1, z] = f"minecraft:redstone_torch[lit={str(lit).lower()}]"


def repeaters(g, runs, delays, closed):
    for (x, y, z, face), n in zip(runs, delays, strict=True):
        g.setdefault((x, y - 1, z), "minecraft:glass")
        g[x, y, z] = (
            f"minecraft:repeater[delay={n},facing={face},locked=false,powered={str(closed).lower()}]"
        )


def wire(g, closed, delays=DELAYS):
    g = g.copy()
    g[3, 7, 0] = p.STONE
    tower(g, (0, 0, 2), closed)
    g[2, -1, 2] = p.STONE
    g[2, 0, 2] = (
        f"minecraft:redstone_wire[east=none,north=side,power={15 if closed else 0},south=none,west=side]"
    )
    g[3, 7, 2] = p.STONE
    repeaters(g, REPEATERS, delays, closed)
    return {(x, y + 1, z): b for (x, y, z), b in g.items()}


def case(
    build,
    lever,
    width,
    site,
    extra,
    *,
    layout=wire,
    mode="riser",
    offset=(0, 1),
    size=(7, 9, 3),
    program=None,
):
    dx, dy = offset
    initial, goal = valve.grids(build, lever)
    initial = layout(initial, True)
    goal = layout(goal, False)
    name = f"{mode}_{width}_{site}_{extra}"
    op, cl = program(width) if program else (opening(width), CLOSE)
    frames = []
    events = []
    base = 0
    for _ in range(3):
        for pg, h, stage, target in ((op, 224, 15, goal), (cl, 96, 20, initial)):
            events.extend(
                dict(tick=base + t, pos=[x + dx, y + dy, 0], action="use")
                for t, (x, y) in clicks(pg)
            )
            base += h + extra
            frames.append((base, stage, target.copy()))
    return dict(
        format=1,
        id=name + "@r0",
        name=name,
        transform="r0",
        levels=c.STAGES,
        size=list(size),
        origin=ORIGINS[site],
        margin=3,
        settle=1,
        ticks=base,
        blocks=sorted([*q, b] for q, b in initial.items()),
        stimuli=events,
    ), frames


def cases(build, lever, **options):
    for key in product((1, 3), range(2), (0, 32)):
        yield case(build, lever, *key, **options)


def grade(f, frames, tr, score, *, floor=FLOOR, last=LAST):
    dx, dy = floor[0] - A[0], floor[1] - A[1]
    result = score(f, frames, tr, floor_offset=dy, x_offset=dx)
    inputs = [e["tick"] for e in f["stimuli"] if tuple(e["pos"]) == floor]
    require(
        len(inputs) == 18
        and {tuple(e["pos"]) for e in f["stimuli"]}
        == {floor, (F[0] + dx, F[1] + dy, 0)},
        "input wiring",
    )
    writes = [
        e for e in tr["entries"] if e["kind"] == "set" and tuple(e["pos"]) == last
    ]
    require(
        [(e["tick"], "powered=true" in e["state"]) for e in writes]
        == [(t + 29, i % 2 == 1) for i, t in enumerate(inputs)],
        "ceiling signal",
    )
    return result | dict(ceiling=[e["tick"] for e in writes])
