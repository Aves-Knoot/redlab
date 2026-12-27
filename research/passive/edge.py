"""Read the torch support through a neighbor and pulse the lower side piston."""

from itertools import product
import handoff as h

SENSORS = (
    "redstone_lamp[lit=true]",
    "note_block[instrument=harp,note=0,powered=true]",
    "dropper[facing=east,triggered=true]",
    "iron_trapdoor[facing=south,half=bottom,open=true,powered=true,waterlogged=false]",
    "waxed_copper_bulb[lit=false,powered=true]",
)
WATCH = "observer[facing=down,powered=false]"


def build(lever, site, duration, sensor, phase):
    f, frames = h.build(lever, site, duration, True, True)
    name = f"edge_{site}_{duration}_{sensor}_{phase}"
    width = f["ticks"] // 3
    delta = duration - 3

    def change(g):
        g[5, 1, 0] = "minecraft:" + SENSORS[sensor]
        g[5, 2, 0] = "minecraft:" + WATCH
        return g

    blocks = change({tuple(b[:3]): b[3] for b in f["blocks"]})
    events = []
    start = 1 + sum(
        n
        for _, n in list(h.steps(h.REDUCED_OPEN.replace(" R! R+", " R+"), duration))[
            :phase
        ]
    )
    for event in f["stimuli"]:
        if event["pos"] == [5, 2, 0]:
            continue
        cycle, t = divmod(event["tick"] - 1, width)
        event["tick"] -= delta * (cycle + int(t + 1 > start))
        events.append(event)
    f.update(
        id=name + "@r0",
        name=name,
        blocks=sorted([*p, b] for p, b in blocks.items()),
        stimuli=events,
        ticks=f["ticks"] - 3 * delta,
    )
    return f, [(t - (1 + (t - 1) // width) * delta, i, change(g)) for t, i, g in frames]


def cases(lever):
    for site, duration, sensor, phase in product(
        range(2), (8, 12), (1, 2, 3), (11, 15)
    ):
        yield build(lever, site, duration, sensor, phase)
