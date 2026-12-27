from pathlib import Path
import json
import tempfile
import unittest

import solve as m


class Planar(unittest.TestCase):
    def test_limits(self):
        line = {(x, 0) for x in range(15)}
        pieces = {(x, 0): m.STONE for x in range(1, 14)}
        pieces[0, 0] = "e"
        self.assertIsNone(m.advance(pieces, (0, 0, "+"), line))
        del pieces[13, 0]
        self.assertIsNotNone(m.advance(pieces, (0, 0, "+"), line))
        self.assertIsNone(m.advance(pieces, (0, 0, "+"), line - {(13, 0)}))
        for block in ("W", "*", "X"):
            pieces[1, 0] = block
            self.assertIsNone(m.advance(pieces, (0, 0, "+"), line))

    def test_source_and_frame(self):
        for k, n in (("stack", 12), ("slider", 11), ("exchange", 12)):
            d = json.loads((m.HERE / (k + ".json")).read_bytes())
            initial = {(x, y): b for x, y, b in d["initial"]}
            aperture = set(map(tuple, d["aperture"]))
            self.assertEqual(len(aperture), 9)
            bounds = set(m.product(*map(range, d["size"])))
            plan = d["plan"]
            states = m.replay(initial, plan, d["opened"], bounds, aperture)
            self.assertIsNotNone(states)
            self.assertEqual(
                sum(states[d["opened"]].get(p) == m.STONE for p in m.frame(aperture)), n
            )
            empty = m.available(states, plan, bounds)
            directions = {}
            for port in d["ports"]:
                if port["source"] is None:
                    self.assertEqual(k, "exchange")
                    continue
                q = tuple(port["source"])
                self.assertIn(q, empty)
                self.assertEqual(
                    directions.setdefault(q, port["target"]), port["target"]
                )
            self.assertIsNone(
                m.replay(initial, plan[:-1], d["opened"], bounds, aperture)
            )

    def test_shared_port(self):
        hits = m.receivers({(0, 3): "e", (0, 4): "e"}, (0, 5), (0, 4))
        self.assertEqual(hits, {(0, 3): "qc", (0, 4): "direct"})
        self.assertIsNone(
            m.assign({(0, 3): [((0, 0), (1, 0), [])], (1, 0): [((0, 0), (0, 1), [])]})
        )

    def test_full_regeneration(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "fresh"
            m.run(out)
            for name in ("stack", "slider", "exchange", "results", "control56"):
                self.assertEqual(
                    (m.HERE / (name + ".json")).read_bytes(),
                    (out / (name + ".json")).read_bytes(),
                )
