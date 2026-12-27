"""Finite, single-layer, serialized stone-door mechanics. Python 3.12+."""

from __future__ import annotations

import argparse
from collections import Counter, deque
from zipfile import ZipFile
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
D = dict(e=(1, 0), w=(-1, 0), u=(0, 1), d=(0, -1))
STONE = "#"


def add(p, d, n=1):
    return (p[0] + n * d[0], p[1] + n * d[1])


def free(b):
    return b == STONE or b in D


def advance(world, action, bounds):
    """One settled edge or one indivisible pulse that ejects its load."""
    x, y, op = action
    p = (x, y)
    k = world.get(p, ".")
    if k.lower() not in D:
        return None
    v = D[k.lower()]
    h = add(p, v)
    t = add(h, v)
    out = world.copy()
    if op == "-":
        if not k.isupper() or world.get(h) != "*":
            return None
        del out[h]
        out[p] = k.lower()
        if free(world.get(t)):
            out[h] = out.pop(t)
    elif op in ("+", "!") and k.islower():
        dest, stack = h, []
        while dest in world:
            if not free(world[dest]) or len(stack) >= 12:
                return None
            stack.append(dest)
            dest = add(dest, v)
        if dest not in bounds or (op == "!" and not stack):
            return None
        for pos in reversed(stack):
            out[add(pos, v)] = out.pop(pos)
        if op == "+":
            out[p], out[h] = k.upper(), "*"
    else:
        return None
    return out


def core(kind, reverse):
    """Two storage patterns beneath the central pair. Door bottoms are y=2 or 3."""
    depth = {"slider": 2, "stack": 3}[kind]
    low = depth - 1
    s = {(3, depth): STONE, (3, depth + 1): STONE, (5, low): "w"}
    if kind == "slider":
        s.update({(3, 0): "U", (3, 1): "*", (1, 1): "e", (2, 1): "u"})
        bounds = {(x, 1) for x in range(1, 6)}
    else:
        s.update({(3, 0): "u", (3, 1): "u"})
        bounds = {(x, 2) for x in range(3, 6)}
    bounds |= {(3, y) for y in range(depth + 2)}
    if reverse:
        s = {(6 - x, y): {"w": "e", "e": "w"}.get(b, b) for (x, y), b in s.items()}
        bounds = {(6 - x, y) for x, y in bounds}
    return depth, s, bounds


def bfs(depth, initial, bounds, pulse, limit, exchange=False):
    """Require both payloads parked under the face, then return to exact closed."""
    right = (5, depth - 1) in initial and initial.get((4, depth - 1)) != "u"
    target = {(3, depth - 1), (4 if right else 2, depth - 1)}
    if exchange:
        target |= {(1, 2), (2, 1)}
    q = deque([(initial, None, ())])
    seen = {(frozenset(initial.items()), False)}
    aperture = door(depth)
    while q:
        s, opened, plan = q.popleft()
        if opened and s == initial:
            return dict(states=len(seen), opened=opened, plan=plan)
        if len(plan) == limit:
            continue
        for p, b in sorted(s.items()):
            if b.lower() not in D:
                continue
            for op in "-" if b.isupper() else "+!" if pulse else "+":
                a = (*p, op)
                nxt = advance(s, a, bounds)
                if nxt is None:
                    continue
                mark = opened
                if (
                    not mark
                    and aperture.isdisjoint(nxt)
                    and all(nxt.get(p) == STONE for p in target)
                ):
                    mark = len(plan) + 1
                key = (frozenset(nxt.items()), bool(mark))
                if key not in seen:
                    seen.add(key)
                    q.append((nxt, mark, plan + (a,)))
    return dict(states=len(seen), plan=None)


def outer(depth, mask, latched):
    s, opening, closing = {}, [], []
    for x in range(2, 5):
        for y in range(depth, depth + 3):
            if x == 3 and y < depth + 2:
                continue
            s[x, y] = STONE
            side = "e" if x == 2 else "w"
            end = "u" if y == depth else "d"
            if x == 3:
                side = end
            elif y != depth + 1:
                bit = (x == 4) + 2 * (y == depth + 2)
                if mask & (1 << bit):
                    side = end
            p = add((x, y), D[side], -2)
            h = add(p, D[side])
            if p in s or h in s:
                return None
            if latched:
                s[p], s[h] = side.upper(), "*"
                opening.append((*p, "-"))
                closing.append((*p, "+"))
            else:
                s[p] = side
                opening.extend([(*p, "+"), (*p, "-")])
                closing.append((*p, "!"))
    return s, opening, closing


def door(depth):
    return set(product(range(2, 5), range(depth, depth + 3)))


def frame(hole):
    return {add(p, v) for p in hole for v in D.values()} - hole


def replay(s, plan, opened, bounds, hole):
    states = [s]
    if any(s.get(p) != STONE for p in hole):
        return None
    for i, action in enumerate(plan, 1):
        end = advance(states[-1], action, bounds)
        if end is None or (i == opened and not hole.isdisjoint(end)):
            return None
        states.append(end)
    if states[-1] != s:
        return None
    return states


def build(kind, reverse, path, mask, latched):
    depth, initial, _ = core(kind, reverse)
    edge = outer(depth, mask, latched)
    if not edge:
        return None
    banks, leave, enter = edge
    if initial.keys() & banks.keys():
        return None
    bounds = set(product(range(7), range(depth + 5)))
    hole = door(depth)
    plan = leave + list(path["plan"]) + enter
    opened = len(leave) + path["opened"]
    states = replay(initial | banks, plan, opened, bounds, hole)
    if not states:
        return None
    swept = set().union(*states)
    # Complete the visible stone border wherever it never impedes motion.
    fixed = {p: STONE for p in frame(hole) - swept}
    s = initial | banks | fixed
    if not replay(s, plan, opened, bounds, hole):
        return None
    return s, plan, opened, bounds, hole


def transform(a, turn):
    s, plan, opened, bounds, hole = a
    height = max(y for _, y in bounds) + 1

    def rot(x, y):
        return [(x, y), (height - 1 - y, x), (6 - x, height - 1 - y), (y, 6 - x)][turn]

    def facing(b):
        if b.lower() not in D:
            return b
        order = "euwd"
        c = order[(order.index(b.lower()) + turn) % 4]
        return c.upper() if b.isupper() else c

    return (
        {rot(*p): facing(b) for p, b in s.items()},
        [(*rot(x, y), op) for x, y, op in plan],
        opened,
        {rot(*p) for p in bounds},
        {rot(*p) for p in hole},
    )


def receivers(s, q, r):
    """Directional strong source at q aimed into r. Include side effects via stone."""
    got = {}
    for p, k in s.items():
        if k.lower() not in D:
            continue
        face = add(p, D[k.lower()])
        above = add(p, D["u"])
        if p == r and q != face:
            got[p] = "direct"
        elif above == r and q != p:
            got[p] = "qc"
        elif s.get(r) == STONE:
            delta = (r[0] - p[0], r[1] - p[1])
            if delta in D.values() and r != face:
                got[p] = "stone"
            elif (delta[0], delta[1] - 1) in D.values() and r != p:
                got[p] = "qc_stone"
    return got


def available(states, plan, bounds):
    blank = bounds - set().union(*states)
    for w, (x, y, op) in zip(states, plan):
        if op == "-":
            blank.discard(add((x, y), D[w[x, y].lower()], 2))
    return blank


def interfaces(s, plan, opened, bounds, hole):
    states = replay(s, plan, opened, bounds, hole)
    assert states
    blank = available(states, plan, bounds)
    ports = sorted(
        (p, add(p, d)) for p in blank for d in D.values() if add(p, d) in bounds
    )
    stages = {}
    for i, (x, y, op) in enumerate(plan):
        p = (x, y)
        if op == "!":
            before = states[i]
            phases = [before, advance(before, (x, y, "+"), bounds), states[i + 1]]
        else:
            phases = [states[i], states[i + 1]]
        for a in phases:
            for base, b in a.items():
                if b.isupper() and b.lower() in D:
                    stages.setdefault(base, []).append(a)
        stages.setdefault(p, []).extend(phases)

    options = {}
    for p, phases in stages.items():
        options[p] = []
        for q, r in ports:
            if abs(p[0] - r[0]) + abs(p[1] - r[1]) > 2:
                continue
            modes = set()
            for t in phases:
                got = receivers(t, q, r)
                if set(got) != {p}:
                    break
                modes.add(got[p])
            else:
                # A two-step QC relay also needs an update next to the piston.
                if "qc_stone" not in modes:
                    options[p].append((q, r, sorted(modes)))
    return options


def assign(options):
    keys = sorted(options, key=lambda p: (len(options[p]), p))

    def visit(idx, used):
        if idx == len(keys):
            return []
        p = keys[idx]
        for q, r, m in options[p]:
            if q in used:
                continue
            end = visit(idx + 1, used | {q})
            if end is not None:
                return [dict(base=p, source=q, target=r, modes=m)] + end
        return None

    return visit(0, set())


def grouped(a, options, count=7, misses=0):
    """Allow co-powered outer banks. Require each core site to remain independent."""
    s, plan, opened, bounds, hole = a
    states = replay(*a)
    banks = {tuple(action[:2]) for action in plan[:count]}
    assert all(op == "-" for _, _, op in plan[:count])
    blank = available(states, plan, bounds)
    choices = {p: [(q, r, modes, {p}) for q, r, modes in options[p]] for p in options}
    for q in sorted(blank):
        for d in D.values():
            r = add(q, d)
            if r not in bounds:
                continue
            hits = receivers(s, q, r)
            if len(hits) < 2 or not hits.keys() <= banks or "qc_stone" in hits.values():
                continue
            if all(
                receivers(t, q, r) == hits
                for t in states[: count + 1] + states[-count - 1 :]
            ):
                for p, m in hits.items():
                    choices[p].append((q, r, [m], set(hits)))
    keys = sorted(options, key=lambda p: (len(choices[p]), p))

    def visit(idx, used, done, budget):
        if idx == len(keys):
            return []
        p = keys[idx]
        if p in done:
            return visit(idx + 1, used, done, budget)
        for q, r, m, group in choices[p]:
            if q in used or group & done:
                continue
            end = visit(idx + 1, used | {q}, done | group, budget)
            if end is not None:
                hits = receivers(s, q, r)
                return [
                    dict(
                        base=t,
                        source=q,
                        target=r,
                        modes=[hits[t]] if len(group) > 1 else m,
                    )
                    for t in sorted(group)
                ] + end
        if budget:
            end = visit(idx + 1, used, done | {p}, budget - 1)
            if end is not None:
                return [dict(base=p, source=None, target=None, modes=[])] + end
        return None

    return visit(0, set(), set(), misses)


def snapshot(a, ports, options):
    s, plan, opened, bounds, hole = a
    return dict(
        size=[max(p[i] for p in bounds) + 1 for i in (0, 1)],
        initial=[[*p, b] for p, b in sorted(s.items())],
        aperture=sorted(hole),
        plan=plan,
        opened=opened,
        ports=ports,
        options=[dict(base=p, candidates=v) for p, v in sorted(options.items())],
    )


def exchange_core(swapped=False):
    s = {
        (0, 1): "e",
        (1, 0): "u",
        (2, 0): "u",
        (3, 0): "U",
        (3, 1): "*",
        (5, 1): "w",
        (1, 1): "u",
        (1, 2): STONE,
        (2, 2): STONE,
        (3, 2): STONE,
        (3, 3): STONE,
    }
    domain = set(s) | {(2, 1), (4, 1)}
    if swapped:
        del s[2, 0], s[1, 2]
        domain.remove((2, 0))
        s[0, 2], s[4, 0], s[4, 2] = "e", "u", "#"
        domain |= set(s)
    return s, domain


def build_extended(path, mask, latched, swapped=False):
    banks, leave, enter = outer(2, mask, latched)
    del banks[2, 2]
    del banks[0, 2]
    if latched:
        del banks[1, 2]
    leave = [a for a in leave if a[:2] != (0, 2)]
    enter = [a for a in enter if a[:2] != (0, 2)]
    if swapped:
        del banks[4, 2], banks[6, 2]
        if latched:
            del banks[5, 2]
        leave = [a for a in leave if a[:2] != (6, 2)]
        enter = [a for a in enter if a[:2] != (6, 2)]
    s, _ = exchange_core(swapped)
    bounds = set(product(range(7), repeat=2))
    hole = door(2)
    plan = leave + list(path["plan"]) + enter
    opened = len(leave) + path["opened"]
    states = replay(s | banks, plan, opened, bounds, hole)
    if not states:
        return None
    fixed = {p: STONE for p in frame(hole) - set().union(*states)}
    if not replay(s | banks | fixed, plan, opened, bounds, hole):
        return None
    return s | banks | fixed, plan, opened, bounds, hole


def project56():
    """Replay a serialized panel schedule against the imported endpoint projection."""
    source = json.loads((ROOT / "records/redstonepedia/56/layout.json").read_text())
    with ZipFile(ROOT / "evidence/controls.zip") as z:
        tr = json.loads(z.read("vanilla/ctrl56_00@r0.json"))

    def project(state):
        out = {}
        for p, b in state.items():
            if b == "minecraft:stone":
                out[p] = STONE
            elif b.startswith("minecraft:sticky_piston["):
                k = b.split("facing=")[1][0]
                out[p] = k.upper() if "extended=true" in b else k
            elif b.startswith("minecraft:piston_head["):
                out[p] = "*"
        return out

    raw = {
        (x, y): source["palette"][ch]
        for y, layer in enumerate(source["layers"])
        for x, ch in enumerate(layer[0])
        if ch != "."
    }
    start = project(raw)
    for p in raw.keys() - start.keys():
        start[p] = "X"
    path = bfs(*core("stack", False), False, 24)
    upper = [(x, 7, "-") for x in (2, 3, 4)]
    sides = [(x, y) for x in (0, 6) for y in (3, 4)]
    opening = upper + [(*p, b) for p in sides for b in "+-"]
    closing = [(x, 7, "+") for x in (2, 3, 4)] + [(*p, "!") for p in sides]
    plan = opening + list(path["plan"]) + closing
    n = len(opening) + path["opened"]
    states = replay(start, plan, n, set(product(range(7), range(9))), door(3))
    if states is None:
        raise ValueError("56 panel replan failed")
    observed = {tuple(t[:2]): t[3] for t in tr["initial"]}
    for tick, index in [(0, 0), (38, n), (59, -1)]:
        for e in tr["entries"]:
            if e["tick"] > tick:
                break
            if e["kind"] == "set":
                observed[tuple(e["pos"][:2])] = e["state"]
        expected = {p: b for p, b in states[index].items() if b != "X"}
        if expected != project(observed):
            raise ValueError(f"control mismatch at {tick}")
    return dict(control="e78k-h5-41b", captured_ticks=[0, 38, 59], opened=n, plan=plan)


def run(dest):
    dest.mkdir(parents=True)

    def write(name, data):
        (dest / (name + ".json")).write_text(json.dumps(data, indent=2) + "\n")

    write("control56", project56())
    cores, screens = {}, []
    # Pick deterministic regression representatives among the complete searches.
    examples = {}
    for kind in ("slider", "stack", "exchange", "swapped"):
        extended = kind in ("exchange", "swapped")
        for reverse in [False] if extended else [False, True]:
            args = (
                (2, *exchange_core(kind == "swapped"))
                if extended
                else core(kind, reverse)
            )
            for pulses in [False, True]:
                path = bfs(*args, pulses, 36 if extended else 24, extended)
                cores[f"{kind}:{int(reverse)}:{int(pulses)}"] = path
                if not path["plan"] or pulses != (kind != "stack"):
                    continue
                for mask in range(0, 16, 4) if extended else range(16):
                    d = (
                        build_extended(path, mask, True, kind == "swapped")
                        if extended
                        else build(kind, reverse, path, mask, True)
                    )
                    for turn in range(4):
                        row = dict(kind=kind, reverse=reverse, mask=mask, turn=turn)
                        screens.append(row)
                        if d is None:
                            row.update(result="collision")
                            continue
                        a = transform(d, turn)
                        states = replay(*a)
                        if not states:
                            raise ValueError("turn failed replay")
                        n = {"exchange": 6, "swapped": 5}.get(kind, 7)
                        options = interfaces(*a)
                        ports = assign(options)
                        result = "individual"
                        if ports is None:
                            ports = grouped(a, options, n)
                            result = "shared" if ports else "gap"
                        row.update(
                            result=result,
                            frame=sum(
                                states[a[2]].get(p) == STONE for p in frame(a[4])
                            ),
                            missing=[p for p, v in options.items() if not v],
                        )
                        if extended:
                            for budget in range(0, len(options) + 1):
                                ports = grouped(a, options, n, budget)
                                if ports:
                                    row["min_missing"] = budget
                                    break
                        if kind == "swapped":
                            continue
                        if kind == "stack" and not (
                            result == "individual"
                            and not reverse
                            and mask == 9
                            and turn == 1
                        ):
                            continue
                        if kind == "slider" and not (
                            ports and not reverse and not mask and turn == 2
                        ):
                            continue
                        if kind == "exchange" and not (mask == 4 and turn == 2):
                            continue
                        if not ports:
                            raise ValueError("no partial port assignment")
                        obj = snapshot(a, ports, options)
                        obj.update(
                            row, outer=n, drops=sum(op == "!" for x, y, op in a[1])
                        )
                        examples[kind] = obj
    if len(examples) != 3:
        raise ValueError("missing example")
    for key, obj in examples.items():
        write(key, obj)
    counts = {
        k: dict(Counter(r["result"] for r in screens if r["kind"] == k))
        for k in ["stack", "slider", "exchange", "swapped"]
    }
    write("results", dict(counts=counts, cores=cores, screens=screens))
    print(json.dumps(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
