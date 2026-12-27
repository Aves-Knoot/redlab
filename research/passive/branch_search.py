"""Screen a physical floor connection and retain schedules with automatic closure."""

import argparse
from collections import Counter
from itertools import batched, product
import json
from pathlib import Path
import subprocess
import verify as v
import branch


def encode(f, frames):
    return dict(
        fixture=f,
        open=sorted([*q, b] for q, b in frames[0][2].items()),
        deadlines=[t for t, _, _ in frames],
    )


def batch(jobs):
    result = subprocess.run(
        [v.BINARY.with_name("physical_drive")],
        input="".join(json.dumps(encode(f, frames)) + "\n" for f, frames in jobs),
        text=True,
        capture_output=True,
        check=True,
    )
    return [json.loads(line) for line in result.stdout.splitlines()]


def trials():
    for aux, delay, offset, shift, last in product(
        ((3, 2, 3), (3, 2, 2), (6, 2, 3)),
        (3, 2, 4),
        (0, 1, -1, 2, -2),
        (0, -2, 2, 1, -1),
        range(171, 181, 2),
    ):
        times = (77 + offset, 129 + shift, 139 + shift, 145 + shift)
        key = dict(aux=list(aux), delay=delay, times=list(times), last=last)
        yield (
            key,
            branch.case(v.build, v.lever, last, 0, 0, aux, delay, times, cycles=1),
        )


def run(root):
    counts = Counter()
    passing = []
    for group in batched(trials(), 24):
        if (root / "STOP").exists():
            raise SystemExit("STOP")
        results = batch([job for _, job in group])
        for (key, _), r in zip(group, results, strict=True):
            status = r["status"]
            v.require(status in ("matched", "mismatch", "escaped", "lost"), str(r))
            if status == "matched":
                v.require(r["checked"] == 2, "partial cycle")
                passing.append(key)
            if status == "mismatch":
                status = {0: "setup", 240: "open", 352: "close"}[r["tick"]]
            counts[status] += 1
    repeated = []
    for key in passing:
        f, frames = branch.case(
            v.build,
            v.lever,
            key["last"],
            0,
            0,
            tuple(key["aux"]),
            key["delay"],
            key["times"],
        )
        result = batch([(f, frames)])[0]
        v.require(
            result["status"] == "matched" and result["checked"] == 6, "repeat failure"
        )
        repeated.append(key)
    return dict(counts=dict(counts), three_cycles=repeated)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    root.mkdir(parents=True)
    report = run(root)
    v.c.dump(root / "report.json", report)
    print(report["counts"])
