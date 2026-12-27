"""Check the H-only upper assembly and the first-cycle initialization error."""

from pathlib import Path
import subprocess
import tempfile
import unittest

import reach as r


class Reach(unittest.TestCase):
    def test_variants(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "run"
            r.run(out)
            self.assertEqual((out / "report.json").read_bytes(),
                             (r.HERE / "report.json").read_bytes())
            report = r.v.c.read(out / "report.json")
            self.assertTrue(all(t["result"]["checked"] == 6 for t in report["trials"]))
            self.assertTrue(all(t["status"] == "mismatch" for t in report["controls"].values()))

    def test_trace(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "in"
            src.mkdir()
            f = r.fixture()
            self.assertEqual({tuple(e["pos"]) for e in f["stimuli"]}, {(5, 6, 0)})
            for wait in (1, 8):
                r.v.c.dump(src / f"{wait}.json", dict(f, settle=wait))
            subprocess.run([r.v.BINARY.with_name("control_trace"), src, root / "out"], check=True)
            for wait in (1, 8):
                tr = r.v.c.read(root / "out" / f"{wait}.json")
                self.assertEqual(tr["initial"], f["blocks"])
                g = {tuple(p[:3]): p[3] for p in tr["initial"]}
                writes = [e for e in tr["entries"] if e["kind"] == "set"][::-1]
                for t in (175, 301, 476, 602, 777, 903):
                    while writes and writes[-1]["tick"] <= t:
                        e = writes.pop()
                        p = tuple(e["pos"])
                        self.assertTrue(all(0 <= a < n for a, n in zip(p, f["size"])))
                        if e["state"] == "minecraft:air":
                            g.pop(p, None)
                        else:
                            g[p] = e["state"]
                    closed = t % 301 == 0
                    target = {(x, y, 0): b for x, y, b in r.grid(closed)}
                    target[5, 6, 0] = r.v.lever("ceiling", "east", closed)
                    if wait == 1 and t == 175:
                        target[2, 4, 0] = target.pop((3, 6, 0))
                    self.assertEqual(g, target)
