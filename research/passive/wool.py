"""Use wool between the output piston and its vibration detector."""

from itertools import product
from settled import BASE, SCULK, TUNED, WOOL, D, STONE
from rig import ORIGINS, c
import returning


def grid(sensor, bridge):
    g = {(x, y): b for x, y, b in BASE["states"][0]}
    for x, y in ((4, 6), (5, 5), (5, 4)):
        g[x, y] = g[x, y].replace("extended=false", "extended=true")
        g[x - 1, y] = "minecraft:piston_head[facing=west,short=false,type=sticky]"
    g[4, 1] = "minecraft:redstone_block"
    g[5, 2] = "minecraft:" + bridge
    g[5, 1] = "minecraft:" + D
    if sensor:
        g[5, 0] = "minecraft:" + sensor
    return g


def cases(lever):
    variants = [(None, WOOL), (SCULK, WOOL), (TUNED, WOOL), (TUNED, STONE)]
    for site, i in product(range(2), range(len(variants))):
        g = grid(*variants[i])
        g[5, 6] = lever("ceiling", "east", True)
        name = f"wool_{site}_{i}"
        yield (
            dict(
                format=1,
                id=name + "@r0",
                name=name,
                transform="r0",
                levels=c.STAGES,
                size=[6, 9, 1],
                origin=ORIGINS[site],
                margin=3,
                settle=1,
                ticks=480,
                blocks=sorted([x, y, 0, b] for (x, y), b in g.items()),
                stimuli=[
                    dict(tick=t, pos=[5, 6, 0], action="use")
                    for t in (1, 121, 241, 361)
                ],
            ),
            [],
        )


def compare(f, java, sim):
    return returning.compare(f, java, sim, 4)
