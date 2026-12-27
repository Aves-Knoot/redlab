"""The opposed stacks with one lower and two upper switches."""

from itertools import product
import handoff as h
import edge
from rig import ORIGINS, c, require

TOP_OPEN = "F+ F-1 F+H+5 H-F-6 F+3 F-1 H+3 H- F!"
TOP_CLOSE = "F! H+1 H-2 F+1 F-"
LOW_OPEN = [1, 4, 6, 10, 14, 18, 22, 23, 25, 28]
LOW_CLOSE = [1, 3, 8, 9, 12, 14]
WATCH = "observer[facing=east,powered=false]"
DUST = "redstone_wire[east=side,north=side,power=0,south=side,west=side]"
REPEATER = "repeater[delay=1,facing=east,locked=false,powered=false]"
BASE = {(5, 1): edge.SENSORS[1], (5, 2): edge.WATCH}
LOWER = {(3, 0): WATCH, (1, 0): WATCH, (0, 0): "stone", (0, 1): DUST}
UPPER = {
    (2, 8): "stone",
    (3, 8): REPEATER,
    (4, 8): REPEATER,
    (5, 8): "stone",
    (5, 7): edge.WATCH,
    (3, 7): "glass",
    (4, 7): "glass",
}


def grid(rows, lever):
    g = h.grid(rows, lever, True)
    for (x, y), b in (BASE | LOWER | UPPER).items():
        g[x, y, 0] = "minecraft:" + b
    return g


def build(lever, site, duration, wait):
    name = f"coupled_{site}_{duration}_{wait}"
    initial = grid(h.CLOSED, lever)
    opened = grid(h.OPEN, lever)
    events = []
    frames = []
    t = 1
    active = {"K"}

    def use(tick, key):
        x, y = h.CONTROLS[key][:2]
        events.append(dict(tick=tick, pos=[x, y, 0], action="use"))
        active.symmetric_difference_update({key})

    for _ in range(3):
        for seq, low, stage, expected in [
            (TOP_OPEN, LOW_OPEN, 15, opened),
            (TOP_CLOSE, LOW_CLOSE, 24, initial),
        ]:
            for changes, n in h.steps(seq, duration):
                for key, op in changes:
                    require((key in active) == (op == "-"), "polarity")
                    use(t, key)
                    if op == "!":
                        require(n > 1, "overlapping pulse")
                        use(t + 1, key)
                t += n
            for k in low:
                use(t + k - 1, "K")
            t += low[-1] - 1 + wait
            require(active == {"K"}, "switch drift")
            frames.append((t - 1, stage, expected.copy()))
    return dict(
        format=1,
        id=name + "@r0",
        name=name,
        transform="r0",
        levels=c.STAGES,
        size=[6, 9, 1],
        origin=ORIGINS[site],
        margin=3,
        settle=1,
        ticks=t - 1,
        blocks=sorted([*p, v] for p, v in initial.items()),
        stimuli=events,
    ), frames


def cases(lever):
    for site, duration, wait in product(range(2), (8, 10, 14), (10, 24)):
        yield build(lever, site, duration, wait)
