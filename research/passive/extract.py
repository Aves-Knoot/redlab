"""Check all upper endpoints and keep initialization disagreements visible."""

import sys
from itertools import product
from pathlib import Path
from rig import require

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reach"))
import reach as r  # noqa: E402


def cases(lever):
    for site, wait in product(range(2), (1, 8)):
        f = r.fixture(site)
        name = f"extract_{site}_{wait}"
        f.update(name=name, id=name + "@r0", settle=wait)
        yield f, []


def grade(f, tr):
    require(
        tr["fixture"] == f["id"]
        and tr["origin"] == f["origin"]
        and tr["ticks"] == f["ticks"]
        and "unsupported" not in tr,
        "identity",
    )
    writes = [e for e in tr["entries"] if e["kind"] == "set"]
    require(
        [
            (e["tick"], e["pos"])
            for e in writes
            if e["state"].startswith("minecraft:lever[")
        ]
        == [(e["tick"], e["pos"]) for e in f["stimuli"]],
        "clicks",
    )
    g = {tuple(p[:3]): p[3] for p in tr["initial"]}
    deltas = []
    events = iter(writes)
    e = next(events, None)
    for t in (175, 301, 476, 602, 777, 903):
        while e and e["tick"] <= t:
            p = tuple(e["pos"])
            require(
                all(0 <= a < n for a, n in zip(p, f["size"], strict=True)), "escape"
            )
            if e["state"] == "minecraft:air":
                g.pop(p, None)
            else:
                g[p] = e["state"]
            e = next(events, None)
        closed = t % 301 == 0
        expected = {(x, y, 0): b for x, y, b in r.grid(closed)}
        expected[5, 6, 0] = r.v.lever("ceiling", "east", closed)
        deltas.append(
            [
                [*p, expected.get(p), g.get(p)]
                for p in sorted(g.keys() | expected.keys())
                if expected.get(p) != g.get(p)
            ]
        )
    return dict(
        initial=sorted(tr["initial"]) == f["blocks"],
        events=len(tr["entries"]),
        deltas=deltas,
    )


def compare(f, java, sim):
    return dict(
        java=grade(f, java),
        simulation=grade(f, sim),
        events_equal=java["entries"] == sim["entries"],
        masks_equal=java["probe"]["powers"] == sim["powers"],
        idle=[t in java["probe"]["flips"] for t in (175, 301, 476, 602, 777, 903)],
    )
