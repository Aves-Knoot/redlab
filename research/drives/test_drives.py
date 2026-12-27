import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import probe
import rig


class Drives(unittest.TestCase):
    def test_outputs(self):
        result = probe.run()
        for name, counts in [("stack", (56, 4)), ("slider", (8, 0))]:
            r = result[name]
            self.assertEqual(len(r["assignments"]), counts[0])
            self.assertTrue(all(len(s["matched"]) == counts[1] for s in r["summary"]))
        self.assertEqual(result, json.loads((rig.HERE / "outputs.json").read_bytes()))

    def test_missing_source(self):
        d = json.loads((probe.ROOT / "research/planar/exchange.json").read_bytes())
        with self.assertRaisesRegex(ValueError, "incomplete routing"):
            list(probe.choices(d))

    def test_replay(self):
        with tempfile.TemporaryDirectory() as td:
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    rig.HERE / "rig.py",
                    Path(td) / "trial",
                    "--replay",
                    probe.ROOT / "evidence/planar-rig.zip",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            rows = json.loads((Path(td) / "trial/report.json").read_bytes())
            self.assertEqual(len(rows), 8)
            self.assertEqual(sum(len(r["open_at"]) for r in rows.values()), 24)
            for name, r in rows.items():
                self.assertEqual(len(r["late"]), 18 if name.endswith("_4_2") else 0)
                self.assertEqual(r["stages"], 66)
