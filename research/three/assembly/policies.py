"""Retrospective policy test. Each policy can query only its own proposed keys."""

from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
from statistics import mean

HERE = Path(__file__).resolve().parent
CARRIERS = ("hss", "hhs", "shh", "ssh", "hhh", "sss")
SPACE = tuple(product(CARRIERS, range(1, 5), range(1, 5), range(1, 5)))
LIMIT, SEEDS = 32, 256


def measured(rows):
    table = {}
    for r in rows:
        design = r["route"]
        key = (
            "".join(x[0] for x in design["carrier"]),
            design["left"],
            design["right"],
            design["feed"],
        )
        score = r["score"]
        passed = score["first_failure"] is None
        if (
            key in table
            or passed != (r["ticks"] is not None)
            or passed != (score["matched"] == score["total"])
        ):
            raise ValueError("Malformed observation")
        table[key] = (passed, score["matched"] / score["total"])
    if set(table) != set(SPACE):
        raise ValueError("Incomplete design table")
    return table


def propose(method, seed, query):
    rng = random.Random(seed)
    seen = set()
    elite = []
    hits = []
    duplicates = 0

    def mutate(key):
        i = rng.randrange(len(key))
        options = CARRIERS if i == 0 else range(1, 5)
        value = rng.choice([v for v in options if v != key[i]])
        return key[:i] + (value,) + key[i + 1 :]

    for step in range(LIMIT):
        for attempt in range(17):
            if step < 8 or step % 16 == 0 or method == "random" or attempt == 16:
                child = rng.choice([g for g in SPACE if g not in seen])
            elif method == "local":
                child = mutate(elite[0][1])
            else:
                (_, a), (_, b) = rng.sample(elite, 2)
                if method == "mutation":
                    child = mutate(a)
                elif method == "crossover":
                    cut = rng.randrange(1, 4)
                    child = a[:cut] + b[cut:]
                    if rng.random() < 0.5:
                        child = mutate(child)
                else:
                    raise ValueError("Unknown policy")
            if child not in seen:
                break
            duplicates += 1
        seen.add(child)
        score = query(child)
        if score[0]:
            hits.append(step + 1)
        elite.append((score, child))
        elite.sort(key=lambda item: item[0], reverse=True)
        del elite[8:]
    return dict(first=hits[0] if hits else None, hits=len(hits), duplicates=duplicates)


def experiment(path):
    rows = json.loads(path.read_bytes())
    table = measured(rows)
    result = {}
    for method in ("random", "local", "mutation", "crossover"):
        runs = [
            propose(method, seed, table.__getitem__) for seed in range(1, SEEDS + 1)
        ]
        result[method] = dict(
            success=sum(r["first"] is not None for r in runs),
            first_by_16=sum((r["first"] or LIMIT + 1) <= 16 for r in runs),
            mean_queries_through_hit_or_budget=mean(r["first"] or LIMIT for r in runs),
            total_hits=sum(r["hits"] for r in runs),
            duplicates=sum(r["duplicates"] for r in runs),
        )
    stages = Counter(
        (r["score"]["first_failure"] or "pass").split(",")[0] for r in rows
    )
    return dict(
        screen_sha256=sha256(path.read_bytes()).hexdigest(),
        seeds=[1, SEEDS],
        budget=LIMIT,
        stages=stages,
        methods=result,
    )


if __name__ == "__main__":
    print(json.dumps(experiment(HERE / "screen.json"), indent=2))
