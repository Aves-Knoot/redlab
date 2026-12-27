"""Search the linked ceiling after the fourth panel reaches the top row."""

from pathlib import Path
import subprocess
import tempfile
import verify as v
import loft
from probe import batch


def ceiling(closed):
    g = loft.grid(v.lever, closed, loft.p.STONE, True)
    return {
        (x, y): b
        for (x, y, z), b in g.items()
        if z == loft.Z
        and "lever[" not in b
        and (y >= 5 or (x >= 3 and y >= 3) or (x, y) == (1, 4))
        and not (x == 0 and y == 5)
    }


def request(closing):
    opened = ceiling(False)
    closed = ceiling(True)
    # After the first 61 game ticks the four ceiling panels share a row.
    ready = opened.copy()
    for x in (1, 2, 3):
        ready[x, 5] = ready.pop((x, 6))
    start, target = (opened, closed) if closing else (ready, opened)
    return dict(
        bounds=[6, 9],
        states=[
            sorted([*pt, b] for pt, b in g.items()) for g in (start, target, start)
        ],
        steps=[[], []],
        levers={"0,7": "ceiling", "2,8": "floor"},
        ports=[(loft.F, (0, 8), False), (loft.A, (2, 7), False)],
        delay=13 if closing else 11,
        pulse=1,
        cycles=1,
        route={
            "from": 0,
            "to": 1,
            "controls": [loft.F, loft.A],
            "depth": 16,
            "limit": 2300 if closing else 1800,
            "short": [1, 3],
        },
    )


def recover():
    rows = batch([request(False), request(True)])
    for closing, row in enumerate(rows):
        v.require(row["status"] == "reached", "missing ceiling route")
        start = 0 if closing else 61
        expected = loft.LINKED_CLOSE if closing else loft.LINKED_OPEN
        clicks = {loft.F: [], loft.A: []}
        for changes, duration in row["path"]:
            for pt, op in changes:
                clicks[tuple(pt)].append(start + 1)
                if op == "!":
                    clicks[tuple(pt)].append(start + 2)
            start += duration
        v.require(
            all(
                ts == [t for t in expected[k] if t > (0 if closing else 61)]
                for k, ts in clicks.items()
            ),
            "ceiling route changed",
        )
        v.require(start + 1 == expected[loft.K][0], "floor handoff")
    return rows


def controls():
    """Test whether the observer is necessary and whether it can replace K."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        jobs = {}
        for mode in ("loft", "loft3"):
            for edit in ("glass", "no_floor", "short"):
                if edit == "short" and mode == "loft3":
                    continue
                f, frames = next(v.cases(mode))
                if edit == "glass":
                    for _, _, g in frames:
                        g[5, 2, loft.Z] = loft.GLASS
                    f["blocks"] = sorted([*k, b] for k, b in frames[-1][2].items())
                elif edit == "no_floor":
                    f["stimuli"] = [
                        e for e in f["stimuli"] if e["pos"] != [*loft.K, loft.Z]
                    ]
                else:
                    period = frames[1][0]
                    f["stimuli"] = [
                        e
                        for e in f["stimuli"]
                        if (e["tick"] - 1) % period + 1 not in {44, 45, 51, 63}
                    ]
                name = mode + "_" + edit
                f.update(name=name, id=name + "@r0")
                filename = f["id"] + ".json"
                jobs[filename] = (f, frames, edit)
                v.c.dump(root / filename, f)
        out = root / "traces"
        subprocess.run([v.BINARY.with_name("control_trace"), root, out], check=True)
        for filename, (f, frames, edit) in jobs.items():
            tr = v.c.read(out / filename)
            try:
                score = v.score(f, frames, tr, depth=loft.Z)
            except ValueError as error:
                v.require(
                    edit == "no_floor"
                    and "stage 15 differs" in str(error)
                    and "(2, 4, 3)" in str(error),
                    str(error),
                )
                print(f["name"], "missed center on first opening")
            else:
                v.require(
                    edit != "no_floor"
                    and score["uses"] == (126 if edit == "short" else 138),
                    "control drift",
                )
                print(f["name"], score["uses"], "clicks in three cycles")


if __name__ == "__main__":
    controls()
    for result in recover():
        print(result)
