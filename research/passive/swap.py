"""Full opposed door with a repeated lower program or two changes of delay."""

from itertools import product
from rig import ORIGINS, c, require
import coupled as q

# Both transitions use the same K sequence. The shorter alternative varies two holds.
SAME = [1, 3, 5, 8, 9, 10, 13, 15, 17, 18, 21, 22, 23, 25, 31, 32, 34, 37]
RETIME = [1, 5, 7, 11, 15, 19, 23, 24, 28, 31]


def build(lever, kind, site, wait, duration=8, offset=0):
    name = f"swap_{kind}_{site}_{wait}_{duration}_{offset}"
    initial = q.grid(q.h.CLOSED, lever)
    opened = q.grid(q.h.OPEN, lever)
    t = 1
    active = {"K"}
    events = []
    frames = []

    def use(tick, key):
        pos = list(q.h.CONTROLS[key][:2]) + [0]
        events.append(dict(tick=tick, pos=pos, action="use"))
        active.symmetric_difference_update({key})

    for _ in range(3):
        for seq, stage, expected in [
            (q.TOP_OPEN, 15, opened),
            (q.TOP_CLOSE, 24, initial),
        ]:
            for changes, n in q.h.steps(seq, duration):
                for key, op in changes:
                    require((key in active) == (op == "-"), "polarity")
                    use(t, key)
                    if op == "!":
                        use(t + 1, key)
                t += n
            t += offset
            low = SAME if kind == "same" else (q.LOW_OPEN if stage == 15 else RETIME)
            for n in low:
                use(t + n - 1, "K")
            t += low[-1] - 1 + wait
            require(active == {"K"}, "switch drift")
            frames.append((t - 1, stage, expected.copy()))
    events.sort(key=lambda e: e["tick"])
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
        blocks=sorted([*p, b] for p, b in initial.items()),
        stimuli=events,
    ), frames


def cases(lever):
    for kind, site, wait in product(("same", "retime"), range(2), (20, 40)):
        yield build(lever, kind, site, wait)
