"""One physical input for the top five panels, including a double extraction."""

import argparse
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "passive"))
from settled import SCULK, TUNED, E, NOTE, q, REPEAT, batch, v  # noqa: E402
from split import encode  # noqa: E402

OPEN = (1, 2, 3, 26, 33, 37, 40, 41, 45, 55, 56)
CLOSE = (1, 2, 7)
H = [5, 6]
LINE = "redstone_wire[east=side,north=none,power=0,south=none,west=side]"


def grid(closed, sensor=SCULK, delay=1, x=4):
    rows = (
        ("..D...", ".d*...", "..d*W.", "####*W", "####*W", "####.w")
        if closed else
        ("..d...", ".dd...", ".###w.", "#...#w", "##..#w", "####.w")
    )
    # The northwest observer occupies (1,8) in both states.
    s = {(i, 8 - j): b for j, row in enumerate(rows) for i, b in enumerate(row)
         if b != "."}
    g = {(i, j): b for i, j, b in encode(s)}

    def powered(block):
        return block.replace("powered=false", "powered=true") if closed else block

    extra = {
        (0, 6): "obsidian", (0, 7): q.DUST, (0, 8): "stone", (1, 8): E,
        (3, 7): E, (4, 7): E, (5, 7): powered(NOTE),
        (3, 8): powered(REPEAT[3]),
        (4, 8): powered("comparator[facing=east,mode=compare,powered=false]"),
        (5, 8): LINE.replace("power=0", "power=15") if closed else LINE,
        (2, 1): "piston[extended=false,facing=up]",
        (3, 1): REPEAT[delay - 1], (3, 0): "stone",
    }
    if sensor:
        extra[x, 1] = sensor
    if x == 5:
        extra.update({(4, 1): LINE, (4, 0): "stone"})
    v.require(not g.keys() & extra.keys(), "overlap")
    g.update({p: "minecraft:" + b for p, b in extra.items()})
    return sorted([*p, b] for p, b in g.items())


def design(sensor=SCULK, delay=1, x=4, opening=OPEN, closing=CLOSE):
    c, o = (grid(flag, sensor, delay, x) for flag in (True, False))
    d = dict(
        states=[c], ports=[[H, [5, 7], True]], levers={"5,6": "ceiling"},
        delay=8, pulse=1, bounds=[6, 9], cycles=3,
        steps=[], durations=[], checkpoints=[],
    )
    for times, goal in [(opening, o), (closing, c)]:
        v.require(times[0] == 1 and len(times) % 2 == 1, "edge polarity")
        for i, t in enumerate(times):
            op = "+" if sum(map(len, d["steps"])) % 2 else "-"
            d["steps"].append([[H, op]])
            d["durations"].append(times[i+1] - t if i+1 < len(times) else 40)
            d["states"].append([])
        d["steps"].extend([[], []])
        d["durations"].extend([40, 40])
        d["states"].extend([[], goal])
        d["checkpoints"].append(len(d["steps"]))
    return d


def fixture(site=0):
    name = f"reach_{site}"
    blocks = [[x, y, 0, b] for x, y, b in grid(True)]
    blocks.append([5, 6, 0, v.lever("ceiling", "east", True)])
    events = []
    start = 0
    for times in (OPEN, CLOSE) * 3:
        for n in times:
            events.append(dict(tick=start + n, pos=[5, 6, 0], action="use"))
        start += times[-1] + 119
    return dict(
        name=name, id=name + "@r0", format=1, transform="r0", levels=v.c.STAGES,
        origin=v.ORIGINS[site], size=[6, 9, 1], margin=3, settle=8, ticks=start,
        blocks=sorted(blocks), stimuli=events,
    )


def run(root):
    root.mkdir(parents=True)
    configs = list(product((SCULK, TUNED), range(1, 5), (4, 5)))
    jobs = [design(*c) for c in configs]
    results = batch(jobs)
    controls = batch([
        design(sensor=None), design(opening=(1,), closing=(1,)), design(closing=(1,))
    ])
    result = dict(
        trials=[dict(sensor=s.split("[")[0], delay=n, x=x, result=r)
                for (s, n, x), r in zip(configs, results, strict=True)],
        controls=dict(zip(("no_sensor", "one_click", "single_close"), controls, strict=True)),
    )
    v.c.dump(root / "report.json", result)
    v.c.dump(root / "drive.json", jobs[0])
    v.c.dump(root / "fixture.json", fixture())
    print(sum(r["status"] == "matched" for r in results), "matched")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
