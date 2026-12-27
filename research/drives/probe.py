"""Translate planar witnesses into timed directional-output experiments."""

import json
from collections import Counter
from itertools import product
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/planar"))
from solve import D, add, advance

BINARY = (
    Path(os.environ.get("CARGO_TARGET_DIR", ROOT / "target"))
    / "release/examples/planar_drive"
)
DIRECTION = dict(w="west", e="east", u="up", d="down")


def encode(state):
    heads = {add(p, D[b.lower()]): b.lower() for p, b in state.items() if b.isupper()}

    def block(p, b):
        if b == "#":
            return "stone"
        if b == "*":
            return f"piston_head[facing={DIRECTION[heads[p]]},short=false,type=sticky]"
        return f"sticky_piston[extended={str(b.isupper()).lower()},facing={DIRECTION[b.lower()]}]"

    return [[*p, "minecraft:" + block(p, b)] for p, b in sorted(state.items())]


def trial(data, delay=6, pulse=2, cycles=3):
    s = {(x, y): b for x, y, b in data["initial"]}
    w, h = data["size"]
    bounds = {(x, y) for x in range(w) for y in range(h)}
    source, active = {}, {}
    for port in data["ports"]:
        p, q, r = (tuple(port[k]) for k in ("base", "source", "target"))
        source[p] = q
        value = (r, s.get(p, ".").isupper())
        if q in active and active[q] != value:
            raise ValueError("inconsistent shared drive")
        active[q] = value
    states, steps = [encode(s)], []
    plan = data["plan"]
    n = data["outer"]
    for i, group in enumerate([plan[:n]] + [[a] for a in plan[n:-n]] + [plan[-n:]]):
        changes = {}
        for x, y, op in group:
            s = advance(s, (x, y, op), bounds)
            if s is None:
                raise ValueError("illegal transition")
            if changes.setdefault(source[x, y], op) != op:
                raise ValueError("conflicting simultaneous drive")
        if i + n == data["opened"] and any(tuple(p) in s for p in data["aperture"]):
            raise ValueError("blocked")
        states.append(encode(s))
        steps.append(list(changes.items()))
    if states[-1] != states[0]:
        raise ValueError("reset")
    return dict(
        states=states,
        steps=steps,
        ports=[(q, r, b) for q, (r, b) in active.items()],
        delay=delay,
        pulse=pulse,
        cycles=cycles,
    )


def batch(jobs):
    result = subprocess.run(
        [BINARY],
        input="".join(json.dumps(j) + "\n" for j in jobs),
        capture_output=True,
        text=True,
        check=True,
    )
    return [json.loads(line) for line in result.stdout.splitlines()]


def choices(data):
    if any(p["source"] is None for p in data["ports"]):
        raise ValueError("incomplete routing")
    shared = Counter(tuple(p["source"]) for p in data["ports"])
    by_base = {tuple(p["base"]): p for p in data["ports"]}
    choices = []
    for o in data["options"]:
        p = tuple(o["base"])
        origin = by_base[p]
        choices.append(
            [origin]
            if shared[tuple(origin["source"])] > 1
            else [
                dict(base=p, source=q, target=r, modes=m) for q, r, m in o["candidates"]
            ]
        )
    for ports in product(*choices):
        if len({tuple(v["source"]) for v in ports}) == len(shared):
            yield dict(data, ports=ports)


def run():
    report = {}
    for name in ("stack", "slider"):
        data = json.loads((ROOT / f"research/planar/{name}.json").read_bytes())
        designs = list(choices(data))
        summary = []
        for delay, pulse in product((4, 6, 10), (2,) if name == "stack" else (1, 2)):
            rows = batch([trial(d, delay, pulse) for d in designs])
            if len(rows) != len(designs) or any(r["status"] == "error" for r in rows):
                raise ValueError("incomplete or unsupported batch")
            matched = [i for i, r in enumerate(rows) if r["status"] == "matched"]
            misses = Counter(str(r["stage"]) for r in rows if r["status"] != "matched")
            summary.append(
                dict(delay=delay, pulse=pulse, matched=matched, first_mismatch=misses)
            )
        report[name] = dict(
            count=len(designs),
            summary=summary,
            assignments=[
                [[*p["source"], *p["target"]] for p in d["ports"]] for d in designs
            ],
        )
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
