"""Move both side levers into a new column. One lever controls both top strokes."""


def single(build, lever, site, h):
    f, frames = build(site, h)
    name = f"single_{site}_{h}"

    def grid(g, stage):
        g[7, 0, 0] = g.pop((5, 1, 1))
        g[7, 3, 0] = g.pop((6, 3, 1))
        for y in (1, 4):
            g[7, y, 0] = lever("floor", "east", "powered=true" in g.pop((6, y, 1)))
        # Insulate the ceiling support from the downward piston.
        g[6, 5, 0] = "minecraft:glass"
        for p in [(6, 6, 0), (5, 6, 1), (4, 6, 1)]:
            del g[p]
        engaged = stage < 4 or 10 <= stage < 14 or stage >= 17
        g[5, 6, 0] = lever("floor", "east", engaged)
        if stage < 4 or stage >= 17:
            g[5, 5, 0] = g[5, 5, 0].replace("extended=false", "extended=true")
            g[5, 4, 0] = "minecraft:piston_head[facing=down,short=false,type=sticky]"
        if 4 <= stage < 10:
            g[4, 6, 0] = g[4, 6, 0].replace("extended=true", "extended=false")
            g[4, 5, 0] = g.pop((4, 4, 0))
        if stage == 17:
            # The right-hand piston advances the pair of stones at stage 18.
            g[5, 3, 0] = g.pop((3, 3, 0))
        return g

    g = grid({tuple(p[:3]): p[3] for p in f["blocks"]}, 0)
    events = []
    starts = iter(t + 1 for t, i, _ in frames if i in (3, 16))
    for e in f["stimuli"]:
        p = tuple(e["pos"])
        if p in ((6, 1, 1), (6, 4, 1)):
            e["pos"] = [7, p[1], 0]
        elif p == (4, 6, 1):
            e.update(pos=[5, 6, 0], tick=next(starts))
        elif p == (6, 6, 0):
            if (e["tick"] - 1) % (f["ticks"] // 3) >= 11 * h + 16:
                continue
            e["pos"] = [5, 6, 0]
        events.append(e)
    events.sort(key=lambda e: e["tick"])
    f.update(
        id=name + "@r0",
        name=name,
        blocks=sorted([*p, b] for p, b in g.items()),
        size=[8, 7, 1],
        stimuli=events,
    )
    return f, [(t, i, grid(d, i)) for t, i, d in frames]


def pair(f, frames, delay):
    """Feed the remaining two left corners from other levers."""
    name = f["name"].replace("single", "paired") + f"_{delay}"

    def grid(g):
        del g[2, 6, 0]
        del g[0, 1, 0]
        g[1, 5, 0] = g[1, 0, 0] = g[0, 1, 0] = "minecraft:stone"
        top = "powered=true" in g[0, 5, 0]
        for x in (1, 2):
            power = 16 - x if top else 0
            g[x, 6, 0] = (
                f"minecraft:redstone_wire[east=side,north=none,power={power},south=none,west=side]"
            )
        powered = "powered=true" in g[2, 0, 0]
        g[1, 1, 0] = (
            f"minecraft:repeater[delay={delay},facing=east,locked=false,powered={str(powered).lower()}]"
        )
        if powered:
            g[0, 2, 0] = g[0, 2, 0].replace("extended=false", "extended=true")
            g[1, 2, 0] = "minecraft:piston_head[facing=east,short=false,type=sticky]"
            g[2, 2, 0] = "minecraft:stone"
        return g

    g = grid({tuple(b[:3]): b[3] for b in f["blocks"]})
    events = [e for e in f["stimuli"] if e["pos"] not in ([0, 1, 0], [2, 6, 0])]
    f.update(
        id=name + "@r0",
        name=name,
        blocks=sorted([*p, b] for p, b in g.items()),
        stimuli=events,
    )
    return f, [(t, i, grid(d)) for t, i, d in frames]
