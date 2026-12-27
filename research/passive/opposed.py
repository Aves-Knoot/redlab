"""Mount the opposed-stack test levers beside their supports in one rear layer."""

from pathlib import Path
from itertools import product
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "alternative"))
from split import BOUNDS, HOLE, trial
from rig import monitor, ORIGINS, require


def fold(mask, stone, delay=6, pulse=1, cycles=1):
    drop = {(5, 3)} | {
        p for i, p in enumerate([(1, 1), (2, 6), (5, 4)]) if mask >> i & 1
    }
    f, frames = trial(omit=drop, cycles=cycles, delay=delay, pulse=pulse)
    cells = {(x, y) for x, y, z, _ in f["blocks"] if z == 1}
    g = {(x, y, z): s for x, y, z, s in f["blocks"] if z == 2}
    for x, y in sorted(cells):
        for u, v, face, side in [
            (0, -1, "floor", "east"),
            (-1, 0, "wall", "east"),
            (1, 0, "wall", "west"),
            (0, 1, "ceiling", "east"),
        ]:
            p = x + u, y + v
            if p not in BOUNDS - HOLE - cells:
                continue
            dx = (1, 1), (2, 6), (5, 4)
            mat = "stone" if p in dx and stone >> dx.index(p) & 1 else "glass"
            g[p[0], p[1], 1] = "minecraft:" + mat
            g[x, y, 1] = (
                f"minecraft:lever[face={face},facing={side},powered={str((x, y) == (5, 2)).lower()}]"
            )
            break
        else:
            raise ValueError("no fitting support")
    f["blocks"] = sorted([*p, b] for p, b in g.items())
    return f, frames


def observe():
    s = monitor()
    for old, new in [
        ("origin.offset(x,y,2)", "origin.offset(x,y,1)"),
        ("row.add(2); row.add(mask);", "row.add(1); row.add(mask);"),
        (
            "origin.offset(2,2,-1),origin.offset(4,4,5)",
            "origin.offset(1,3,-2),origin.offset(3,5,4)",
        ),
    ]:
        require(s.count(old) == 1, "monitor drift")
        s = s.replace(old, new)
    return s


def cases():
    for site, h, pulse in product(range(2), (4, 6, 8), range(1, 3)):
        f, frames = fold(7, 4, h, pulse, 3)
        f["name"] = f"opposed_{site}_{h}_{pulse}"
        f["id"] = f["name"] + "@r0"
        f["origin"] = ORIGINS[site]
        f["size"][2] = 2
        f["settle"] = 1
        for p in f["blocks"]:
            p[2] -= 1
        for e in f["stimuli"]:
            e["pos"][2] -= 1
        static = {tuple(p[:3]): p[3] for p in f["blocks"] if p[2] == 0}
        expected = []
        for n, g in enumerate(frames, 1):
            for e in f["stimuli"]:
                if (n - 1) * h < e["tick"] <= n * h:
                    q = tuple(e["pos"])
                    static[q] = (
                        static[q].replace("true", "false")
                        if "true" in static[q]
                        else static[q].replace("false", "true")
                    )
            expected.append(
                (
                    n * h,
                    1 + (n - 1) % 24,
                    static | {(x, y, z - 1): v for (x, y, z), v in g.items()},
                )
            )
        yield f, expected
