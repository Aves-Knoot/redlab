"""Generate the shared three pulses with two observers and two delay paths."""

from itertools import product
import outline
import perimeter as p
import valve
from rig import ORIGINS, c, require

FLOOR = outline.FLOOR
TRIGGER = (10, 6, 0)
TAIL = (8, 6, 3)
FRONT = (9, 6, 0)
REAR = (8, 6, 1)
GLASS = "minecraft:glass"


def repeater(face, delay=1, on=False):
    return f"minecraft:repeater[delay={delay},facing={face},locked=false,powered={str(on).lower()}]"


def dust(*sides, power=0, up=None):
    return (
        "minecraft:redstone_wire["
        + ",".join(
            f"{s}="
            + (
                str(power)
                if s == "power"
                else "up"
                if s == up
                else "side"
                if s in sides
                else "none"
            )
            for s in ("east", "north", "power", "south", "west")
        )
        + "]"
    )


def circuit(g, lever, closed):
    g = outline.wire(g, closed)
    g[8, 6, 0] = p.STONE
    g[FRONT] = p.observer("east")
    g[TRIGGER] = lever("ceiling", "east", not closed)
    g[10, 7, 0] = GLASS
    g[10, 6, 1] = p.observer("north")
    g[10, 6, 2] = p.STONE
    for x, z, face in [
        (9, 2, "east"),
        (8, 1, "south"),
        (10, 3, "north"),
        (9, 4, "east"),
        (8, 4, "east"),
        (7, 3, "south"),
    ]:
        g[x, 6, z] = repeater(face)
        g[x, 5, z] = GLASS
    for x, z, sides in [
        (8, 2, ("north", "east", "west", "south")),
        (7, 2, ("east", "south")),
        (10, 4, ("north", "west")),
        (7, 4, ("north", "east")),
    ]:
        g[x, 6, z] = dust(*sides)
        g[x, 5, z] = GLASS
    g[TAIL] = lever("ceiling", "east", False)
    g[8, 7, 3] = GLASS
    return g


def case(build, lever, last, site, extra):
    closed, opened = valve.grids(build, lever)
    initial = circuit(closed, lever, True)
    goal = circuit(opened, lever, False)
    op = {TRIGGER: [1], FLOOR: [10, 78, 130, 140, 146], TAIL: [81, 103, last, last + 2]}
    cl = {TRIGGER: [1], FLOOR: [7]}
    return fixture(
        f"triplet_{last}_{site}_{extra}",
        [11, 10, 5],
        initial,
        goal,
        op,
        cl,
        site,
        extra,
    )


def fixture(name, size, initial, goal, op, cl, site, extra, cycles=3, close_wait=112):
    frames = []
    events = []
    base = 0
    for _ in range(cycles):
        for pg, h, stage, target in (
            (op, 240, 15, goal),
            (cl, close_wait, 20, initial),
        ):
            times = sorted((t, q) for q, ts in pg.items() for t in ts)
            require(len(dict(times)) == len(times), "simultaneous uses")
            events.extend(
                dict(tick=base + t, pos=list(q), action="use") for t, q in times
            )
            base += h + extra
            frames.append((base, stage, target.copy()))
    return dict(
        format=1,
        id=name + "@r0",
        name=name,
        transform="r0",
        levels=c.STAGES,
        size=size,
        origin=ORIGINS[site],
        margin=3,
        settle=1,
        ticks=base,
        blocks=sorted([*q, b] for q, b in initial.items()),
        stimuli=events,
    ), frames


def cases(build, lever):
    for key in product((175, 177), range(2), (0, 32)):
        yield case(build, lever, *key)


def grade(f, frames, tr, score, *, branch=None):
    row = score(f, frames, tr, floor_offset=2, x_offset=2)

    def changes(pos):
        return [
            (e["tick"], "powered=true" in e["state"])
            for e in tr["entries"]
            if e["kind"] == "set" and tuple(e["pos"]) == pos
        ]

    def uses(pos):
        return [e["tick"] for e in f["stimuli"] if tuple(e["pos"]) == pos]

    def edges(times):
        return [(t, i % 2 == 0) for i, t in enumerate(times)]

    first = uses(TRIGGER)
    require(len(first) == 6 and len(uses(TAIL)) == 12, "control count")
    require(
        changes(FRONT) == edges([t + dt for t in first for dt in (1, 3)]), "first pulse"
    )
    expected = sorted(
        [t + dt for t in first for dt in (5, 7, 11, 13)] + [t + 1 for t in uses(TAIL)]
    )
    require(changes(REAR) == edges(expected), "delayed pulses")
    if branch is None:
        require(row["uses"] == 36 and len(uses(FLOOR)) == 18, "floor inputs")
        ceiling = [t + 29 for t in uses(FLOOR)]
    else:
        require(row["uses"] == 30 and len(uses(branch)) == 12, "branch inputs")
        for start, (end, _, _) in zip(row["opens"], frames[1::2], strict=True):
            require(
                [
                    (e["tick"], tuple(e["pos"]))
                    for e in f["stimuli"]
                    if start < e["tick"] <= end
                ]
                == [(start + 1, TRIGGER)],
                "one use to close",
            )
        floor = sorted(
            [t + (9 if i % 2 == 0 else 5) for i, t in enumerate(first)]
            + [t + 1 for t in uses(branch)]
        )
        require(
            changes((4, 2, 1)) == [(t, i % 2 == 1) for i, t in enumerate(floor)],
            "floor timing",
        )
        row["floor"] = floor
        ceiling = [t + 30 for t in floor]
    require(
        changes(outline.LAST) == [(t, i % 2 == 1) for i, t in enumerate(ceiling)],
        "ceiling signal",
    )
    return row | dict(trigger=first, rear=expected)
