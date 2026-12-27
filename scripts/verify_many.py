"""Run independent placement matrices concurrently with separate worlds and logs."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
from time import monotonic

from archive import archive
import vanilla


def verify(job):
    binary, root, name, source, interval = job
    path = root / name
    started = monotonic()
    with (root / (name + ".log")).open("x") as log:
        status = subprocess.run(
            [
                binary,
                "verify",
                source / "build.schem",
                source / f"interval-{interval}.json",
                path,
                "--matrix",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            cwd=vanilla.ROOT,
        )
    if status.returncode == 0:
        archive(path, root / (name + ".zip"))
    return dict(
        name=name,
        interval=interval,
        status=status.returncode,
        seconds=round(monotonic() - started, 3),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("sources", type=Path, nargs="+")
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=2)
    parser.add_argument(
        "--binary", type=Path, default=vanilla.ROOT / "target/release/redlab"
    )
    args = parser.parse_args()
    root = args.out.resolve()
    jobs = []
    for index, d in enumerate(args.sources):
        protocols = sorted(d.glob("interval-*.json"))
        if not protocols or not (d / "build.schem").is_file():
            parser.error(f"Expected a build and interval protocols in {d}")
        for f in protocols:
            hold = int(f.stem.removeprefix("interval-"))
            if not (
                1 <= hold <= 256
                and f.name == f"interval-{hold}.json"
                and json.loads(f.read_bytes())["interval"] == hold
            ):
                parser.error(f"Inconsistent interval in {f}")
            jobs.append(
                (
                    args.binary.resolve(),
                    root,
                    f"build-{index}-{hold}",
                    d.resolve(),
                    hold,
                )
            )
    root.mkdir(parents=True)
    os.environ.setdefault(
        "REDLAB_JAVA_CPUS", str(max(1, (os.cpu_count() or 1) // args.jobs))
    )
    limits = vanilla.limits()
    vanilla.prepare(vanilla.CACHE)
    start = monotonic()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(verify, jobs))
    report = dict(
        jobs=args.jobs,
        jvm=limits,
        seconds=round(monotonic() - start, 3),
        results=results,
    )
    (root / "suite.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    if any(r["status"] for r in results):
        raise SystemExit("One or more matrices failed. See suite logs.")


if __name__ == "__main__":
    main()
