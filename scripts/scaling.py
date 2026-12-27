"""Compare local worker counts on identical batches, retaining a deterministic score digest."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import json
from pathlib import Path
import time

import campaign as c


def run(n, size):
    with ExitStack() as stack:
        workers = []
        for _ in range(n):
            worker = c.Worker()
            stack.callback(worker.close)
            workers.append(worker)
        pool = stack.enter_context(ThreadPoolExecutor(max_workers=n))
        space = c.Space("rp63", workers[0].spec, 13173, "guided")
        genes = []
        for i in range(space.n):
            g = space.gene(i)
            if g is not None:
                genes.append(g)
            if len(genes) == size:
                break
        c.require(len(genes) == size, "Insufficient search space")
        c.evaluate(pool, workers, "rp63", genes[:32])
        peak, base = c.usage(workers)
        rows = []
        start = time.monotonic()
        for i in range(0, len(genes), 256):
            rows.extend(c.evaluate(pool, workers, "rp63", genes[i : i + 256]))
            mem, cpu = c.usage(workers)
            peak = max(peak or 0, mem or 0)
        elapsed = time.monotonic() - start
        return dict(
            workers=n,
            candidates=len(rows),
            seconds=round(elapsed, 4),
            per_second=round(size / elapsed, 2),
            peak_sampled_mib=peak,
            cpu_seconds=round(cpu - base, 2) if cpu is not None else None,
            accepted=sum(r["status"] == "screened" for r in rows),
            digest=c.digest(rows),
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--size", type=int, default=1024)
    args = p.parse_args()
    c.require(256 <= args.size <= 16000, "Use 256 to 16000 trials")
    results = []
    with args.output.open("x") as out:
        for n in (1, 4, 8, 8, 4, 1):
            row = run(n, args.size)
            print(json.dumps(row), file=out, flush=True)
            print(n, row["per_second"], flush=True)
            results.append(row)
            c.require(row["digest"] == results[0]["digest"], "Worker results disagree")
