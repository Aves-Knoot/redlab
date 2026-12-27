"""Search for stable one-click motion and measure return on the second click."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import batched, product
import argparse
from pathlib import Path
from random import Random
from one_input import CHOICES, SCULK, TUNED, HOLE, trial, batch, v
from verify import coupled as q, edge

AIR, STONE, _, LAMP, NOTE, _, _, E, W, U, D = CHOICES
SENSE = (SCULK, TUNED)
WOOL = "white_wool"
REPEAT = tuple(q.REPEATER.replace("delay=1", f"delay={n}") for n in range(1, 5))
# The first option at each position reproduces the K-only control.
PADS = {
    (0, 7): (AIR, *SENSE, U, D, E, W, STONE, NOTE, LAMP),
    (5, 6): (AIR, *SENSE, U, D, E, W, STONE, NOTE, LAMP),
    (0, 8): ("glass", *SENSE, D, STONE, WOOL, E, W),
    (2, 8): (STONE, *SENSE, E, D, AIR, WOOL, NOTE, LAMP),
    (3, 8): (*REPEAT, E, W, *SENSE, STONE, WOOL, AIR),
    (4, 8): (*REPEAT, E, W, *SENSE, STONE, WOOL, AIR),
    (5, 8): (STONE, *SENSE, D, WOOL, AIR),
    (3, 7): ("glass", STONE, WOOL, U, D, E, W, NOTE, LAMP),
    (4, 7): ("glass", STONE, WOOL, U, D, E, W, NOTE, LAMP),
    (5, 7): (D, *SENSE, U, W, STONE, WOOL, NOTE, LAMP, AIR),
    (5, 2): (D, *SENSE, W, STONE, WOOL, AIR),
    (5, 1): (*edge.SENSORS[:2][::-1], edge.SENSORS[2], STONE, WOOL, *SENSE),
    (5, 0): (AIR, *SENSE, STONE, WOOL, U, W),
    (3, 0): (E, *SENSE, D, U, STONE, WOOL, AIR),
    (1, 0): (E, *SENSE, U, STONE, WOOL, AIR),
    (0, 1): (q.DUST, *SENSE, U, D, E, STONE, WOOL, AIR),
    (0, 0): (STONE, *SENSE, U, E, WOOL, AIR),
}
BASE = trial("K", 0, 0, 0)
RIM = {(x, y) for x in range(1, 4) for y in (2, 6)} | {
    (x, y) for x in (0, 4) for y in range(3, 6)
}


def layout(g, reset=False):
    def edit(rows):
        blocks = [p for p in rows if tuple(p[:2]) not in PADS]
        for ((x, y), opts), k in zip(PADS.items(), g, strict=True):
            if opts[k]:
                blocks.append([x, y, "minecraft:" + opts[k]])
        return blocks

    closed, opened = map(edit, (BASE["states"][0], BASE["states"][3]))
    return dict(
        BASE,
        states=[closed, [], [], opened, [], [], closed],
        cycles=1,
        checkpoints=[6] if reset else [3, 6],
    )


def metric(r):
    if r["status"] == "error":
        return ("escape" if r["reason"] == "motion outside bounds" else "error"), None
    if r["status"] == "matched" or r["stage"] == 6:
        return "opened", None
    if not r["stage"]:
        return "setup", None
    v.require(r["stage"] == 3, "unexpected checkpoint")
    wrong = {tuple(p[:2]) for p, _, _ in r["diff"]}
    free = tuple(sorted(HOLE - wrong))
    frame = len(RIM - wrong)
    quiet = not r["pending"] and all(
        "moving_piston" not in b and "phase=active" not in b for _, _, b in r["diff"]
    )
    return ("quiet" if quiet else "busy"), (free, frame, len(wrong))


def propose(rng, bank):
    if not bank or rng.random() < 0.25:
        g = [0] * len(PADS)
        g[:2] = rng.choices(range(3), k=2)
        n = rng.randint(1, 7)
    else:
        g = list(rng.choice(bank))
        if rng.random() < 0.18:
            other = rng.choice(bank)
            g[10:] = other[10:]
        n = rng.choice((1, 1, 1, 2, 2, 3, 4))
    for i in rng.sample(range(len(PADS)), n):
        g[i] = rng.randrange(len(list(PADS.values())[i]))
    return tuple(g)


def run(root, rounds, workers, seed):
    root.mkdir(parents=True)
    rng = Random(seed)
    archive = {}
    seen = set()
    counts = Counter()
    errors = Counter()
    hist = Counter()
    hits = []
    follow = []

    def evaluate(pool, jobs):
        return [r for part in pool.map(batch, batched(jobs, 32)) for r in part]

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i in range(rounds):
            if (root / "STOP").exists():
                raise SystemExit("STOP")
            bank = [e[1] for e in archive.values()]
            genes = []
            if not i:
                genes = [
                    (a, b) + (0,) * (len(PADS) - 2)
                    for a, b in product(range(3), repeat=2)
                ]
                seen.update(genes)
            while len(genes) < 192:
                g = propose(rng, bank)
                if g not in seen:
                    seen.add(g)
                    genes.append(g)
            for g, r in zip(
                genes, evaluate(pool, [layout(g) for g in genes]), strict=True
            ):
                tag, m = metric(r)
                counts[tag] += 1
                if tag == "error":
                    errors[r["reason"]] += 1
                if tag == "opened":
                    hits.append([g, r])
                if m is None:
                    continue
                free, frame, wrong = m
                hist[(tag, len(free))] += 1
                if tag == "quiet" and len(free) >= 3:
                    follow.append((g, free))
                key = (tag, free)
                rank = (frame, -wrong, -sum(bool(e) for e in g))
                if key not in archive or rank > archive[key][0]:
                    archive[key] = (rank, g)
            if i % 5 == 0:
                print(
                    i,
                    counts,
                    len(archive),
                    {
                        t: max((n for phase, n in hist if phase == t), default=0)
                        for t in ("quiet", "busy")
                    },
                    flush=True,
                )
        keep = [(tag, free, rank, g) for (tag, free), (rank, g) in archive.items()]
        scores = evaluate(pool, [layout(e[-1], True) for e in keep])
        rows = []
        for (tag, free, rank, g), r in zip(keep, scores, strict=True):
            rows.append(
                dict(
                    gene=g,
                    phase=tag,
                    free=free,
                    frame=rank[0],
                    wrong=-rank[1],
                    return_status=r["status"],
                    return_diff=len(r.get("diff", []))
                    if r["status"] != "error"
                    else None,
                    return_pending=r.get("pending", 0),
                    reason=r.get("reason"),
                )
            )
        rows.sort(
            key=lambda e: (
                e["phase"] == "quiet",
                len(e["free"]),
                e["return_status"] == "matched",
                e["frame"],
                -e["wrong"],
            ),
            reverse=True,
        )
        matched = []
        returns = Counter()
        for part in batched(follow, 192):
            if (root / "STOP").exists():
                raise SystemExit("STOP")
            checks = evaluate(pool, [layout(g, True) for g, _ in part])
            for (g, free), r in zip(part, checks, strict=True):
                outcome = r.get("reason", r["status"])
                returns[f"{len(free)}_{outcome}"] += 1
                if outcome == "matched":
                    matched.append(dict(gene=g, free=free))
        report = dict(
            returns=dict(returns),
            reversible=matched,
            seed=seed,
            rounds=rounds,
            counts=dict(counts),
            errors=dict(errors),
            histogram={f"{t}_{n}": v for (t, n), v in hist.items()},
            hits=hits,
            archive=rows,
        )
        v.c.dump(root / "settled.json", report)
        return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--rounds", type=int, default=50)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--seed", type=int, default=931)
    args = p.parse_args()
    print(run(args.out, args.rounds, args.workers, args.seed)["counts"])
