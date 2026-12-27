"""Extend the shared lever to both upper-right pistons on the exchange."""

import re

BANK = (3, 6, 1)


def link(build, site, h, delay):
    fixture, frames = build(site, h, 0)
    name = f"linked_{site}_{h}_{delay}"
    initial = {tuple(p[:3]): p[3] for p in fixture["blocks"]}
    del initial[6, 3, 1]
    initial[5, 5, 1] = initial[6, 4, 1] = "minecraft:stone"
    initial[5, 6, 1] = (
        "minecraft:redstone_wire[east=side,north=none,power=15,south=none,west=side]"
    )
    initial[6, 5, 1] = (
        "minecraft:redstone_wire[east=side,north=none,power=14,south=none,west=up]"
    )
    initial[5, 5, 0] = initial[5, 5, 0].replace("extended=false", "extended=true")
    initial[5, 4, 0] = "minecraft:piston_head[facing=down,short=false,type=sticky]"
    events = []
    # Open at stage 4. Close near the start of stage 17, while the existing
    # pulse above the observer can still update the side piston.
    starts = iter(t + 1 for t, i, _ in frames if i == 16)
    for e in fixture["stimuli"]:
        pos = tuple(e["pos"])
        if pos == BANK:
            continue
        if pos == (6, 4, 1):
            e["pos"] = list(BANK)
            if (e["tick"] - 1) % (fixture["ticks"] // 3) != 3 * h:
                e["tick"] = next(starts) + delay
        events.append(e)
    events.sort(key=lambda e: e["tick"])
    fixture.update(
        name=name,
        id=name + "@r0",
        blocks=sorted([*p, v] for p, v in initial.items()),
        stimuli=events,
    )
    for _, i, expected in frames:
        closed = i < 4 or i >= 17
        del expected[6, 3, 1]
        for p, value in initial.items():
            if p[2] and p != (6, 1, 1):
                if not closed:
                    value = re.sub(r"power=\d+", "power=0", value).replace(
                        "powered=true", "powered=false"
                    )
                expected[p] = value
        if closed:
            # All seven linked pistons hold their original positions here.
            for p in (
                [(x, y, 0) for x in range(3) for y in (2, 3, 4)]
                + [(x, y, 0) for x in (3, 4) for y in (4, 5, 6)]
                + [(5, 4, 0), (5, 5, 0), (5, 3, 0), (6, 3, 0)]
            ):
                expected[p] = initial[p]
    return fixture, frames
