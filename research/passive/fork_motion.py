"""Explore every reachable settled grid in the fixed seven-panel piston model."""

from collections import Counter
from itertools import product
from pathlib import Path
import argparse
from settled import HOLE, RIM, v
import forked
from solve import advance, D


def start():
    s = {(5, 6): "X"}
    for p, b in forked.grid(True).items():
        if "sticky_piston" in b:
            direction = b.split("facing=")[1][0]
            s[p] = direction.upper() if "extended=true" in b else direction
        elif "piston_head" in b:
            s[p] = "*"
        elif b == "minecraft:stone" and p in HOLE | RIM:
            s[p] = "#"
        else:
            s[p] = "X"
    return s


def run(root):
    root.mkdir(parents=True)
    first = start()
    states = [first]
    seen = {frozenset(first.items())}
    counts = Counter()
    observed = set()
    edges = 0
    maxframe = {}
    bounds = set(product(range(6), range(9)))
    for i, s in enumerate(states):
        if i % 256 == 0 and (root / "STOP").exists():
            raise SystemExit("STOP")
        free = HOLE - s.keys()
        observed.update(free)
        key = str(len(free))
        counts[key] += 1
        maxframe[key] = max(maxframe.get(key, 0), sum(s.get(p) == "#" for p in RIM))
        for (x, y), k in s.items():
            if k.lower() not in D:
                continue
            for op in "-" if k.isupper() else "+!":
                dest = advance(s, (x, y, op), bounds)
                if dest is None:
                    continue
                edges += 1
                value = frozenset(dest.items())
                if value not in seen:
                    seen.add(value)
                    states.append(dest)
    result = dict(
        start=sorted([*p, b] for p, b in first.items()),
        states=len(states),
        legal_edges=edges,
        histogram=dict(counts),
        best_frame=maxframe,
        never_empty=sorted(HOLE - observed),
    )
    v.c.dump(root / "fork_motion.json", result)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    print(run(p.parse_args().out))
