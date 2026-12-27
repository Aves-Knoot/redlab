import json
import unittest
import policies as p


class Replay(unittest.TestCase):
    def test_proposals(self):
        prefix = None
        for method in ("random", "local", "mutation", "crossover"):
            seen = []

            def score(key):
                self.assertIn(key, p.SPACE)
                self.assertNotIn(key, seen)
                seen.append(key)
                return False, 0

            result = p.propose(method, 1, score)
            self.assertEqual(len(seen), p.LIMIT)
            self.assertIsNone(result["first"])
            if method == "random":
                prefix = seen[:8]
            else:
                self.assertEqual(seen[:8], prefix)

    def test_coverage(self):
        rows = json.loads((p.HERE / "screen.json").read_bytes())
        table = p.measured(rows)
        self.assertEqual(len(table), 384)
        self.assertEqual(sum(r[0] for r in table.values()), 8)
        with self.assertRaises(ValueError):
            p.measured(rows[:-1])
        with self.assertRaises(ValueError):
            p.measured(rows + [rows[0]])

    def test_reproduction(self):
        self.assertEqual(
            p.experiment(p.HERE / "screen.json"),
            json.loads((p.HERE / "policies.json").read_bytes()),
        )
