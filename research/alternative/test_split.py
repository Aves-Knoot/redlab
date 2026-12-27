import json
from pathlib import Path
import tempfile
import unittest

import split


class Opposed(unittest.TestCase):
    def test_channel_bound(self):
        keys = list(split.partitions())
        self.assertEqual(len(set(keys)), 52)
        self.assertEqual([k for k in keys if split.mechanism(k)], ["FPRFS", "FPRSB"])

    def test_full_border(self):
        groups, _, actions, states = split.mechanism("FPRFS")
        self.assertEqual(len(groups), 5)
        self.assertEqual(sum(map(len, groups.values())), 15)
        self.assertEqual(sum(map(len, actions)), 58)
        self.assertEqual(states[0], states[-1])
        opened = states[len(split.OPEN)]
        self.assertTrue(split.HOLE.isdisjoint(opened))
        stones = {p for p, b in opened.items() if b == "#"}
        self.assertEqual(stones, split.frame(split.HOLE))
        self.assertEqual(len(stones), 12)
        self.assertEqual(split.blocked(split.swept(actions), 0), [(5, 3)])

    def test_results(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "results"
            split.run(out)
            for filename in ("results.json", "fixture.json", "mechanism.json"):
                self.assertEqual(
                    (out / filename).read_bytes(), (split.HERE / filename).read_bytes()
                )
        rows = json.loads((split.HERE / "results.json").read_text())["matrix"]
        self.assertEqual(len(rows), 12)
        for row in rows:
            if (row["config"]["delay"], row["config"]["pulse"]) == (4, 2):
                self.assertEqual(row["stages"], [16, 17, 40, 41, 64, 65])
            else:
                self.assertEqual((row["status"], row["checks"]), ("matched", 72))
