"""Inject named validation faults in memory. Never present them as Minecraft outcomes."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from .audit import HERE, OFFSETS, audit, declared_cells, run, summarize

FOLDER = HERE / "negatives"
PILOT = gzip.decompress((FOLDER / "pilot56.json.gz").read_bytes())
CASES = json.loads((FOLDER / "cases.json").read_bytes())


def inject(case):
    trace = json.loads(PILOT)
    counted = declared_cells("56")
    if "add_at_rest" in case:
        trace["initial"].append(case["add_at_rest"])
    elif "omit_from_count" in case:
        counted.remove(tuple(case["omit_from_count"]))
    elif "drop_neighbors" in case:
        tick, *target = case["drop_neighbors"]
        trace["entries"] = [e for e in trace["entries"]
                            if not (e["tick"] == tick and e["phase"] == "input"
                                    and e["kind"] == "neighbor" and e["pos"] == target)]
    elif "collision_at_open" in case:
        trace["probe"]["walkable"][trace["probe"]["flips"][1] - 1] = False
    elif "offset_index" in case:
        i = case["offset_index"]
        trace["fixture"] = f"ctrl56_{i:02}@r0"
        trace["origin"] = [a + d for a, d in zip(trace["origin"], OFFSETS[i])]
        end_open = trace["probe"]["flips"][1] - 1
        insert_at = next(i for i, e in enumerate(trace["entries"]) if e["tick"] > end_open)
        trace["entries"].insert(insert_at, {
            "tick": end_open, "phase": "block_entities", "kind": "set",
            "pos": case["obstruct_after_open"], "state": "minecraft:stone",
        })
    else:
        raise ValueError("unknown fault")
    return trace, counted


class AuditTests(unittest.TestCase):
    def test_pilot(self):
        self.assertEqual(sha256(PILOT).hexdigest(),
                         "f56887b34a7f39e37e4c970d32178fa49f224a073cb14b38a9860144e6261109")
        self.assertEqual(audit(json.loads(PILOT), "56", declared_cells("56")), "pass")

    def test_individual_faults(self):
        for case in CASES:
            with self.subTest(name=case["name"]):
                trace, counted = inject(case)
                self.assertEqual(audit(trace, "56", counted), case["expect"])

    def test_offset_identity_and_incomplete_coverage(self):
        case = next(c for c in CASES if c["name"] == "offset_dependent")
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "ctrl56_00@r0.json").write_bytes(PILOT)
            other = directory / "ctrl56_01@r0.json"
            other.write_bytes(PILOT)
            report = run(directory, "56")
            self.assertEqual(report["audit"], "untested")
            self.assertEqual(report["by_offset"][:2], ["pass", "untested"])
            synthetic, _ = inject(case)
            other.write_text(json.dumps(synthetic), encoding="utf-8")
            report = run(directory, "56")
            self.assertEqual(report["by_offset"][:2], ["pass", case["expect"]])
            self.assertEqual(report["audit"], "fail")
            self.assertEqual(report["by_offset"].count("untested"), 30)

    def test_only_one_offset_works(self):
        case = next(c for c in CASES if c["name"] == "offset_dependent")
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "ctrl56_00@r0.json").write_bytes(PILOT)
            for i in range(1, len(OFFSETS)):
                synthetic, _ = inject(dict(case, offset_index=i))
                (directory / f"ctrl56_{i:02}@r0.json").write_text(json.dumps(synthetic), encoding="utf-8")
            report = run(directory, "56")
            self.assertEqual(report["by_offset"], ["pass"] + [case["expect"]] * 31)
            self.assertEqual(report["audit"], "fail")

    def test_absent_observations(self):
        for missing in ("entries", "initial", "probe", "levels"):
            trace = json.loads(PILOT)
            del trace[missing]
            self.assertEqual(audit(trace, "56", declared_cells("56")), "untested")
        trace = json.loads(PILOT)
        trace["probe"]["walkable"].pop()
        self.assertEqual(audit(trace, "56", declared_cells("56")), "untested")
        self.assertEqual(summarize(["pass"] * 31), "untested")
        self.assertEqual(summarize(["pass"] * 32), "pass")
