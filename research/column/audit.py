"""Reconstruct every input phase from the column matrix, on disk or archived."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from search import WARMUP, require


def timings(trace, interval, size):
    """Compute times from the last incorrect frame, counting the click as tick 1."""
    require(trace["ticks"] == WARMUP + interval * 24, "unexpected duration")
    state = {tuple(s[:3]): s[3] for s in trace["initial"]}
    writes = iter(e for e in trace["entries"] if e["kind"] == "set")
    e = next(writes, None)
    last_bad = [0] * 24
    last_blocked = [0] * 12
    for t in range(trace["ticks"] + 1):
        while e and e["tick"] == t:
            p = tuple(e["pos"])
            if e["state"] == "minecraft:air":
                state.pop(p, None)
            else:
                if t > WARMUP:
                    require(p[1] > 0 and all(0 <= x < n for x, n in zip(p, size)), "escaped")
                state[p] = e["state"]
            e = next(writes, None)
        if t == WARMUP:
            baseline = state.copy()
            require(len(state) == 34 and min(p[1] for p in state) == 1, "bad scaffold removal")
            (base,) = [p for p, b in state.items() if b == "minecraft:sticky_piston[extended=false,facing=up]"]
            (back,) = [p for p, b in state.items() if b == "minecraft:slime_block" and p[1] == 6]
            face = {(base[0], y, base[2]) for y in range(3, 6)}
            carrier = {(back[0], y, back[2]) for y in (4, 5)}
            # The motor side is two cells wide. The base sits on the outer edge.
            axis = 0 if size[0] == 3 else 2
            passage = {(x, y, z) for x in range(size[0]) for z in range(size[2])
                       for y in range(3, 6) if abs((x, y, z)[axis] - base[axis]) <= 1}
            require(len(passage) == 24 and passage.isdisjoint(state), "blocked before start")
            require(face | carrier <= passage, "unexpected axes")
            free = passage - face - carrier
        if t <= WARMUP:
            continue
        phase, dt = divmod(t - WARMUP - 1, interval)
        if phase % 2:
            if not passage.isdisjoint(state):
                last_blocked[phase // 2] = dt + 1
            good = state == baseline
        else:
            good = free.isdisjoint(state) and all(state.get(p) == "minecraft:stone" for p in face)
            good &= all(state.get(p) == "minecraft:slime_block" for p in carrier)
        if not good:
            last_bad[phase] = dt + 1
    require(e is None, "nonmonotone writes or bad duration")
    require(max(last_bad) <= interval - 3, "unstable endpoint")
    return [(a + 1, b + 1, c + 1) for a, b, c in zip(last_bad[::2], last_blocked, last_bad[1::2])]


def check(read, reference, vanilla=False):
    matrix = json.loads(read("results.json"))
    protocol = json.loads(read("protocol.json"))
    interval = protocol["interval"]
    require(protocol == json.loads((reference / f"interval-{interval}.json").read_bytes()), "wrong protocol")
    require(read("build.schem") == (reference / "build.schem").read_bytes(), "wrong schematic")
    expected = {(tuple(origin), prefix + r) for origin in ((0, 100, 0), (15, 100, -1))
                for prefix in ("", "m") for r in ("r0", "r90", "r180", "r270")}
    observations = Counter()
    events = 0
    for row in matrix:
        filename = row["fixture"] + ".json"
        f, trace = [json.loads(read(d + "/" + filename)) for d in ("fixtures", "engine")]
        expected.remove((tuple(f["origin"]), f["transform"]))
        require(row["fixture"] == f["id"] == trace["fixture"] and f["origin"] == trace["origin"], filename)
        require(row["engine"] == dict(matched=4908, total=4908, first_failure=None), filename)
        if vanilla:
            java = json.loads(read("vanilla/" + filename))
            require(java["mc_version"] == "26.3" and java["source"] == "vanilla", filename)
            require(java["fixture"] == f["id"] and java["origin"] == f["origin"], filename)
            require(row["vanilla"] == row["engine"] and sorted(java["initial"]) == sorted(trace["initial"])
                    and java["entries"] == trace["entries"], filename)
            trace = java
        observations.update(timings(trace, interval, f["size"]))
        events += len(trace["entries"])
    require(not expected and observations == {(6, 8, 10): 192}, f"unexpected trials {observations}")
    return dict(interval=interval, backend="vanilla+engine" if vanilla else "engine",
                trials=len(matrix), events=events, cycles=observations.total(),
                closed=6, clear=8, reset=10)


def audit(source, reference):
    if source.is_dir():
        return check(lambda name: (source / name).read_bytes(), reference)
    with ZipFile(source) as z:
        hashes = json.loads(z.read("sha256.json"))

        def read(name):
            body = z.read(name)
            require(sha256(body).hexdigest() == hashes[name], name)
            return body

        return check(read, reference, True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path, nargs="+")
    parser.add_argument("--reference", type=Path, default=Path(__file__).parent / "best")
    args = parser.parse_args()
    for source in args.sources:
        print(json.dumps(audit(source, args.reference)))
