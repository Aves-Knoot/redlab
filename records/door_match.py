"""Replay the published Nucleation door behavior on the original and derived builds."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
# schematic, byte identity, lever x, first doorway x, solid door material
CASES = {
    "original": (
        "records/door/piston_door2x2.schem",
        "84abb492dc57718ce2c279f29f5ddac5ab0e179159c8b4ee380f77d003564b31",
        2, 5, "iron_block",
    ),
    "optimized": (
        "discoveries/door-2x2/build.schem",
        "98669a0397041a421920e2a8a9e16122b049d1fd7df89b4302663eb8950e34d5",
        0, 2, "smooth_stone",
    ),
}


def protocol(name, hold):
    """Check every aperture cell every tick, with the first 2 push ticks in motion."""
    _, _, lever, left, material = CASES[name]
    cells = [[x, y, 0] for y in (1, 2) for x in (left, left + 1)]
    # 103 ticks = 3 until closed plus 100 more. Also check the reverse stroke.
    interval = 103 if hold else 10
    samples = range(1, interval + 1)
    return {
        "name": name + ("_hold" if hold else "_cycles"),
        "inputs": [[lever, 4, 0]],
        "cycles": 1 if hold else 4,
        "interval": interval,
        "on": [[t, cell, "moving_piston" if t < 3 else material]
               for t in samples for cell in cells],
        "off": [[t, cell, "air"] for t in samples for cell in cells],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("validate", "verify"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", type=Path, default=ROOT / "redlab")
    parser.add_argument("--matrix", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    for name, (relative, digest, *_) in CASES.items():
        source = ROOT / relative
        if sha256(source.read_bytes()).hexdigest() != digest:
            parser.error(f"input changed: {source}")
        for hold in (False, True):
            test = protocol(name, hold)
            path = output / (test["name"] + ".json")
            path.write_text(json.dumps(test) + "\n", encoding="utf-8")
            run = output / test["name"]
            command = [args.binary.resolve(), args.action, source, path, run]
            if args.matrix:
                command.append("--matrix")
            subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
