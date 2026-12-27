"""Run with python3 -B -m unittest discover -s research/column."""

from collections import Counter
import itertools
import json
from pathlib import Path
import unittest

import search


HERE = Path(__file__).parent
GENE = (2, 0, 0, "obsidian")


class Column(unittest.TestCase):
    def setUp(self):
        self.cells = search.circuit(json.loads(search.MOTOR.read_bytes()), *GENE)

    def test_coverage_and_controls(self):
        rows = [json.loads(line) for line in (HERE / "screen.jsonl").read_text().splitlines()]
        summary = json.loads((HERE / "summary.json").read_bytes())
        keys = list(itertools.product(range(1, 5), range(5), range(5), ("obsidian", "stone")))
        self.assertEqual([tuple(row["gene"]) for row in rows], keys)
        self.assertEqual(Counter(row["status"] for row in rows), summary["outcomes"])
        result = {tuple(row["gene"]): row for row in rows}
        self.assertEqual(result[GENE], summary["winner"])
        self.assertEqual(result[1, 0, 0, "obsidian"]["status"], "reset")
        self.assertEqual(result[2, 0, 0, "stone"]["status"], "close")

    def test_exported_protocol(self):
        layout = json.loads((HERE / "best/layout.json").read_bytes())
        cells = {(x, y, z): layout["palette"][c] for y, layer in enumerate(layout["layers"])
                 for z, row in enumerate(layer) for x, c in enumerate(row) if c != "."}
        self.assertEqual(cells.keys(), self.cells.keys())
        for pos, b in cells.items():
            if b.startswith("redstone_wire["):
                self.assertIn("power=0", b)
            else:
                self.assertEqual(self.cells[pos], b)
        for h in (20, 28):
            p = json.loads((HERE / f"best/interval-{h}.json").read_bytes())
            self.assertEqual(p, json.loads(json.dumps(search.protocol(cells, h, 12))))
            self.assertEqual((len(p["on"]), len(p["off"])), (75, 324))

    def test_screen_rejects_bad_frames(self):
        f = search.fixture(self.cells)
        trace = dict(initial=f["blocks"], ticks=f["ticks"], origin=f["origin"], entries=[])
        self.assertEqual(search.assess(trace, self.cells)["status"], "close")
        trace["entries"] = [dict(kind="set", state="minecraft:stone", pos=[3, 1, 1], tick=1)]
        self.assertEqual(search.assess(trace, self.cells)["status"], "escape")
        trace["initial"].pop()
        self.assertEqual(search.assess(trace, self.cells)["status"], "settle_occupancy")

    def test_last_three_samples(self):
        f = search.fixture(self.cells)
        before = {p: "minecraft:" + b for p, b in self.cells.items()}
        # Adversarial frames to test endpoint scoring, not a mechanical simulation.
        changes = {p: "minecraft:stone" for p in search.FACE}
        changes.update({p: "minecraft:slime_block" for p in search.CARRIER})
        changes[search.LEVER] = before[search.LEVER].replace("false", "true")
        entries = []
        for phase in range(4):
            for pos, b in changes.items():
                state = before.get(pos, "minecraft:air") if phase % 2 else b
                entries.append(dict(kind="set", state=state, pos=pos, tick=phase*20 + 18))
        trace = dict(initial=f["blocks"], ticks=f["ticks"], origin=f["origin"], entries=entries)
        self.assertEqual(search.assess(trace, self.cells), dict(status="screened", close=18, reset=18))
        entries[-1]["tick"] += 1
        self.assertEqual(search.assess(trace, self.cells)["status"], "reset")
