"""Perturb the stack handoff and run physical controls for the opposed rig."""

import argparse
from collections import Counter
from itertools import batched, product
from pathlib import Path
import subprocess
import tempfile

from through import BIN, build, score, verify


def turn():
    f, frames = build(0, 10, cycles=1)

    def state(b):
        return b.replace("south", "east").replace("north", "west")

    f["size"].reverse()
    f["blocks"] = sorted([z, y, x, state(b)] for x, y, z, b in f["blocks"])
    for e in f["stimuli"]:
        e["pos"].reverse()
    return f, [
        (tick, n, {(z, y, x): state(b) for (x, y, z), b in g.items()})
        for tick, n, g in frames
    ]


def controls():
    for rise, retry, finish in product(range(5), range(6), (False, True)):
        f, frames = build(0, 10, False, 1, rise, retry, finish)
        yield f"timing_{rise}_{retry}_{int(finish)}", f, frames
    f, frames = build(0, 10, cycles=1)
    f["stimuli"] = [e for e in f["stimuli"] if e["pos"][0]]
    yield "bank_idle", f, frames
    yield "east", *turn()


def run(root):
    root.mkdir(parents=True)
    result = {}
    for batch in batched(controls(), 10):
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        with tempfile.TemporaryDirectory(dir=root) as td:
            folder, engine = Path(td) / "input", Path(td) / "engine"
            folder.mkdir()
            for label, f, _ in batch:
                f["id"] = label + "@r0"
                verify.c.dump(folder / (label + ".json"), f)
            subprocess.run([BIN, folder, engine], check=True)
            for label, f, frames in batch:
                tr = verify.c.read(engine / (label + ".json"))
                try:
                    score(f, frames, tr)
                except ValueError as e:
                    result[label] = str(e)
                else:
                    result[label] = "matched"
    verify.c.dump(root / "sweep.json", result)
    print(Counter(v.split(" differs")[0] for v in result.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
