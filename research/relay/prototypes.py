"""Reconstruct the two preliminary one-input builds and summarize their live runs."""

import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASES = {"wide": (10, 950, (64, 76)), "base": (6, 780, (60, 72))}


def prepare(name, out):
    depth, warm, holds = CASES[name]
    src = HERE / f"{name}.json"
    data = json.loads(src.read_bytes())
    grid = {
        (x, y, z): data["palette"][b]
        for y, layer in enumerate(data["layers"])
        for z, row in enumerate(layer)
        for x, b in enumerate(row)
        if b != "."
    }
    (lever,) = [list(p) for p, v in grid.items() if v.startswith("minecraft:lever[")]
    out.mkdir(parents=True)
    subprocess.run(
        [ROOT / "target/release/redlab", "export", src, out / "build.schem"], check=True
    )
    for h in holds:
        protocol = dict(
            name=f"relay_{h}",
            inputs=[lever],
            cycles=6,
            interval=h,
            construct=True,
            scaffold=True,
            warmup=warm,
            on=[
                [t, [x, y, 0], "stone"]
                for t in range(h - 2, h + 1)
                for x in range(3, 6)
                for y in range(4, 7)
            ]
            + [[h, lever, "lever[powered=true]"]],
            off=[
                [h, list(k), grid.get(k, "air").removeprefix("minecraft:")]
                for k in product(range(9), range(11), range(depth))
            ],
        )
        (out / f"interval-{h}.json").write_text(json.dumps(protocol, indent=2) + "\n")


def summarize(out, name, folder):
    reports = []
    for h in CASES[name][2]:
        with ZipFile(folder / f"build-0-{h}.zip") as z:
            protocol = json.loads((out / f"interval-{h}.json").read_bytes())
            protocol["before"] = []
            if json.loads(z.read("protocol.json")) != protocol or (
                out / "build.schem"
            ).read_bytes() != z.read("build.schem"):
                raise ValueError("Different test")
            rows = json.loads(z.read("results.json"))
            if (
                len({r["fixture"] for r in rows}) != len(rows)
                or len(rows) != 16
                or any(
                    r["status"] != "valid_for_test"
                    or r["divergence"] is not None
                    or r["engine"] != r["vanilla"]
                    or r["engine"]["first_failure"] is not None
                    for r in rows
                )
            ):
                raise ValueError("Incomplete test")
            hashes = json.loads(z.read("sha256.json"))
            if any(
                sha256(z.read(k)).hexdigest() != digest for k, digest in hashes.items()
            ):
                raise ValueError("Hash mismatch")
            reports.append(dict(interval=h, hashes=hashes, results=rows))
    (out / "runs.json").write_text(json.dumps(reports, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", choices=CASES)
    parser.add_argument("out", type=Path)
    parser.add_argument("--captures", type=Path)
    args = parser.parse_args()
    prepare(args.design, args.out)
    if args.captures:
        summarize(args.out, args.design, args.captures)
