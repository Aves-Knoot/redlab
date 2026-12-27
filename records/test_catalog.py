"""Regression checks for provenance, scoping and non-destructive imports."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

if __package__:
    from . import catalog
else:
    import catalog


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.rows = catalog.read(catalog.DATABASE)
        self.historical = next(r for r in self.rows if r["id"] == "sacred-2017")

    def test_exact_release(self):
        output = subprocess.check_output(
            [sys.executable, catalog.__file__, "list", "--category", "door-3x3",
             "--release", "26.3"],
            text=True, encoding="utf-8"
        )
        records = [json.loads(line) for line in output.splitlines()]
        self.assertIn("squid-26143-26.3", {r["id"] for r in records})
        self.assertTrue(all(r["scope"] == "release" and r["minecraft_version"] == "26.3"
                            and r["category"] == "door-3x3" for r in records))
        self.assertNotIn(self.historical, records)

    def test_units(self):
        self.assertEqual(self.historical["volume"], 56)
        self.assertIsNone(self.historical["block_count"])
        control = next(r for r in self.rows if r["id"] == "bulb-comparator-control")
        self.assertEqual((control["volume"], control["block_count"]), (4, 3))
        catalog.validate(dict(control, opening_gt=0, objective="opening_gt"))

    def test_rejections(self):
        for patch in (
            {"dimensions": [7, 8]}, {"dimensions": [7, 8, True]}, {"volume": 55},
            {"block_count": 57}, {"opening_gt": -1}, {"entities_required": True},
            {"survival": 0}, {"directional": "false"}, {"sources": []},
            {"sources": ["file:///x"]}, {"checked_utc": "2016-02-29"},
            {"established": "2025-02-29"}, {"verification": "world_record"},
            {"scope": "release", "minecraft_version": "1.21+"},
            {"scope": "release"}, {"objective": "block_count"}, {"typo": 1},
        ):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                catalog.validate(self.historical | patch)

    def test_safe_merge(self):
        with TemporaryDirectory() as folder:
            base, incoming, out = (Path(folder) / f for f in ("base", "new", "out"))
            base.write_text(json.dumps(self.rows), encoding="utf-8")
            for data in ('[{"id":"x","id":"y"}]', "[]", json.dumps([self.historical])):
                incoming.write_text(data, encoding="utf-8")
                with self.assertRaises(ValueError):
                    catalog.merge(base, incoming, out)
                self.assertFalse(out.exists())
            new = dict(self.historical, id="another-study")
            incoming.write_text(json.dumps([new]), encoding="utf-8")
            catalog.merge(base, incoming, out)
            self.assertEqual(catalog.read(out), self.rows + [new])
            with self.assertRaises(FileExistsError):
                catalog.merge(base, incoming, base)
            self.assertEqual(catalog.read(base), self.rows)


if __name__ == "__main__":
    unittest.main()
