"""Drive both edges of the opposed assembly from one vibration detector."""

from itertools import product
from settled import E, WOOL, STONE, NOTE, TUNED, q, edge
from rig import c, ORIGINS, require
import wool
import returning

BULB = "waxed_copper_bulb[lit=false,powered=false]"
LOWER = {(4, 0): E, (3, 0): E, (2, 0): NOTE, (3, 1): WOOL}
UPPER = {(2, 8): BULB, (1, 8): E, (0, 8): STONE, (0, 7): q.DUST, (0, 6): "obsidian"}
INPUT = edge.SENSORS[1]
REMOTE = "minecraft:repeater[delay=1,facing=south,locked=false,powered=true]"


def grid(upper):
    g = wool.grid(TUNED, WOOL)
    for p, b in (LOWER | (UPPER if upper else {})).items():
        g[p] = "minecraft:" + b
    return g


def fixture(lever, site, upper, source, delay=120, cycles=2):
    name = f"forked_{site}_{int(upper)}_{source}_{delay}"
    blocks = [[x, y, 0, b] for (x, y), b in grid(upper).items()]
    z = {"internal": 0, "wall": 1, "repeater": 2}[source]
    if z:
        blocks.append([5, 6, 0, "minecraft:" + INPUT])
    if z == 2:
        blocks.extend(
            [
                [5, 6, 1, REMOTE],
                [5, 5, 1, "minecraft:glass"],
                [5, 5, 2, "minecraft:glass"],
            ]
        )
    blocks.append(
        [
            5,
            6,
            z,
            lever(("ceiling", "wall", "floor")[z], "south" if z else "east", True),
        ]
    )
    return dict(
        format=1,
        id=name + "@r0",
        name=name,
        transform="r0",
        levels=c.STAGES,
        origin=ORIGINS[site],
        margin=3,
        settle=1,
        ticks=cycles * 2 * delay,
        size=[6, 9, z + 1],
        blocks=sorted(blocks),
        stimuli=[
            dict(tick=t, pos=[5, 6, z], action="use")
            for t in range(1, cycles * 2 * delay, delay)
        ],
    )


def cases(lever):
    for site, upper, source in product(
        range(2), (False, True), ("internal", "wall", "repeater")
    ):
        yield fixture(lever, site, upper, source), []


def compare(f, java, sim):
    n = len(f["stimuli"])
    row = returning.compare(f, java, sim, n)
    for key, tr in (("java", java), ("simulation", sim)):
        writes = [e for e in tr["entries"] if e["kind"] == "set"]
        pulses = [
            (e["tick"], e["state"].endswith("powered=true]"))
            for e in writes
            if e["pos"] == [5, 6, 1] and "repeater[" in e["state"]
        ]
        if f["size"][2] == 3:
            require(
                pulses
                == [(e["tick"] + 1, bool(i % 2)) for i, e in enumerate(f["stimuli"])],
                "repeater output",
            )
        row[key]["repeater"] = list(map(list, pulses))
        row[key]["external_motion"] = any(
            e["pos"][2] != 0
            and not e["state"].startswith(("minecraft:lever[", "minecraft:repeater["))
            for e in writes
        )
    return row
