import json
from pathlib import Path
import tempfile
import unittest

import search

HERE = Path(__file__).parent


class PlanarOutputs(unittest.TestCase):
    def test_conflict(self):
        j, blank = search.fixture()
        a, b = search.conflict(blank)
        self.assertEqual(
            [p["source"] for p in a["ports"] + b["ports"]], [(6, 4), (6, 4)]
        )
        self.assertNotEqual(a["ports"][0]["target"], b["ports"][0]["target"])
        self.assertEqual({p for p, _, _ in j["ports"]} - blank, {(7, 3)})

    def test_reproduce(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "drive"
            search.run(out)
            for path in ("compact.json", "drive.json", "report.json"):
                self.assertEqual((out / path).read_bytes(), (HERE / path).read_bytes())
        report = json.loads((HERE / "report.json").read_text())
        self.assertEqual(len(report["channels"]), 8)
        for case in report["timings"]:
            self.assertEqual(
                case["result"]["status"],
                "matched" if case["delay"] >= 7 else "mismatch",
            )
        for item in report["omitted"] + report["substitutions"]:
            self.assertEqual(item["result"]["status"], "mismatch")
