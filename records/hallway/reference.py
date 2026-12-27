"""Optional offline cross-check using the original Piston Door Bench Python grader.

Only the grader is used. Its Java kernel is replaced by a reader of actual
recorded Java 26.3 snapshots and writes from this project's GameTest harness.
"""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check import AIR, ARCHIVE, CASES, STONE, read, require, replay

PINS = {
    "__init__": "e95168874e1e3bf76ff8a760c3182c70c585c8f2cea07e563ecefc4aa6417f32",
    "grade": "baa9a55c7cc1acd6b8b683e11882518244b5f6c60c20d4c240e6ccedc3d42888",
    "rules": "5edcf870a49565a7c355b4344da8186abfd60c6bd73b84e3632b6e7be98ee11f",
    "validate": "01a619fc9c49582534c79667c90a1a68118855bde2a7b51bc3a8294a37a1c96b",
}


def local(pos):
    return tuple(x-y for x, y in zip(pos, [23, 23, 24]))


class Replay:
    def __init__(self, bundle):
        self.bundle = bundle
        self.cases = iter(CASES[:12])

    def run_job(self, job):
        label, turn, _ = next(self.cases)
        trace = json.loads(self.bundle.read(f"vanilla/{label}@{turn}.json"))
        require(job["origin"] == [x+y for x, y in zip(trace["origin"], [23, 23, 24])],
                "origin mismatch")
        world = {local(b[:3]): b[3] for b in trace["initial"]}
        fixed = {tuple(b[:3]): b[3] for b in job["frozen"]}
        require(all(world.get(p, AIR) == s for p, s in fixed.items()), "frozen cell mismatch")
        ignore = set(fixed).union(map(tuple, job["ignore"]))
        swept = set(world)-ignore
        writes = defaultdict(list)
        for e in trace["entries"]:
            if e["kind"] == "set":
                writes[e["tick"], e["phase"] == "input"].append((local(e["pos"]), e["state"]))

        def apply(t, instant):
            for p, raw in writes.pop((t, instant), []):
                require(p not in fixed, "write in hallway")
                if raw == AIR:
                    world.pop(p, None)
                else:
                    world[p] = raw
                    if p not in ignore:
                        swept.add(p)

        def pattern():
            def value(p):
                s = world.get(p, AIR)
                if s == AIR:
                    return "."
                if s == STONE:
                    return "#"
                return "m" if s.startswith("minecraft:moving_piston") else "?"
            return "".join(value((x, y, 0)) for y in range(2) for x in range(2))

        t = 0
        report = []
        for step in job["steps"]:
            op = step["op"]
            row = dict(label=step["label"]) if "label" in step else {}
            if op == "place":
                require({tuple(b[:3]): b[3] for b in step["blocks"]} == world, "wrong blocks")
            elif op == "lever":
                require(any(list(p) == step["pos"] for p, _ in writes[t+1, True]), "wrong click")
                apply(t+1, True)
            elif op == "snapshot":
                row["cells"] = [[*p, raw] for p, raw in world.items()]
            elif op == "run":
                timeline = [pattern()]
                last = count = 0
                quiet = False
                for elapsed in range(1, step["max_ticks"]+1):
                    t += 1
                    prev = world.copy()
                    apply(t, False)
                    timeline.append(pattern())
                    changed = len({p for p in world.keys() | prev.keys() if world.get(p) != prev.get(p)})
                    count += changed
                    if changed or any(b.startswith("minecraft:moving_piston") for b in world.values()):
                        last = elapsed
                    if elapsed-last >= step.get("quiet", 10**9) and elapsed >= step.get("min_ticks", 0):
                        quiet = True
                        break
                row.update(door=timeline, last_change_tick=last, quiescent=quiet,
                           changes_total=count, changes=[])
            else:
                require(op == "clear", "unexpected step")
            report.append(row)
        require(t == trace["ticks"] and not writes and not trace["entities"], "trace coverage")
        low, high = job["region"]["min"], job["region"]["max"]
        require(all(all(a <= b <= c for a, b, c in zip(low, p, high)) for p in swept), "escape")
        return dict(steps=report, entity_seen=None, frozen_violation=None, escaped=False,
                    swept=dict(min=list(map(min, zip(*swept))), max=list(map(max, zip(*swept)))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path, help="local mc-evals checkout at 126b4e6")
    args = parser.parse_args()
    src = args.repository.resolve() / "grader"
    # Only the reviewed source bytes may be imported. Ignore sibling packages,
    # precompiled modules and import hooks in the supplied checkout.
    with TemporaryDirectory() as root:
        dest = Path(root) / "pdgrader"
        dest.mkdir()
        for module, digest in PINS.items():
            path = src / "pdgrader" / (module + ".py")
            data = path.read_bytes()
            require(sha256(data).hexdigest() == digest, f"Unexpected {module}")
            (dest / path.name).write_bytes(data)
        sys.path.insert(0, root)
        try:
            from pdgrader.grade import grade, translation_pass_rate
        finally:
            sys.path.pop(0)

    replay(ARCHIVE)
    with ZipFile(ARCHIVE) as bundle:
        reader = Replay(bundle)
        design = read(Path(__file__).with_name("door.json"))
        result = grade(reader, design, 2, "seamless", "final")
        rates = translation_pass_rate(reader, design, 2, "seamless", "final")
        require(result["valid"] and rates["passed"] == rates["of"] == 11, "grader rejected replay")
        fields = ["valid", "flips_passed", "open_ticks", "close_ticks", "reset_ticks",
                  "dims", "volume", "block_count", "warnings"]
        print(json.dumps(dict(replayed={k: result[k] for k in fields}, robustness=rates), indent=2))
