"""Run with REDLAB_BIN pointing to a built redlab executable for interchange tests."""

from hashlib import sha1, sha256
import json
import math
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from .convert import HERE, convert


def read(path):
    return json.loads(path.read_bytes())


def blocks(fixture):
    return {(x, y, z): fixture["palette"][c].removeprefix("minecraft:")
            for y, layer in enumerate(fixture["layers"])
            for z, row in enumerate(layer)
            for x, c in enumerate(row) if c != "."}


def dimensions(points):
    return [max(axis) - min(axis) + 1 for axis in zip(*points)]


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.manifest = read(HERE / "manifest.json")

    def test_byte_identity(self):
        pins = [(HERE / "LICENSE", self.manifest["license"])]
        pins.extend((HERE / label / "source.txt", pin)
                    for label, pin in self.manifest["designs"].items())
        self.assertFalse(self.manifest["independent_discovery"])
        for path, pin in pins:
            data = path.read_bytes()
            self.assertEqual(sha256(data).hexdigest(), pin["sha256"])
            git_object = f"blob {len(data)}\0".encode() + data
            self.assertEqual(sha1(git_object).hexdigest(), pin["blob"])

    def test_conversion_and_coordinates(self):
        for label, lever, material in [
            ("56", [3, 8, 0], "stone"), ("63", [7, 8, 0], "oak_log[axis=y]"),
        ]:
            folder = HERE / label
            source = (folder / "source.txt").read_text(encoding="utf-8")
            result = convert(source)
            layout, ports = result["layout"], result["ports"]
            self.assertEqual(read(folder / "layout.json"), layout)
            self.assertEqual(read(folder / "ports.json"), ports)
            self.assertEqual(layout["origin"], [-2, -3, 0])
            self.assertEqual(ports["source_origin"], layout["origin"])
            self.assertEqual(ports["lever"], lever)
            self.assertEqual(ports["door"], [2, 3, 0])
            for key in ("door", "lever"):
                self.assertEqual([a + b for a, b in zip(layout["origin"], ports[key])],
                                 ports["source_" + key])
            grid = blocks(layout)
            self.assertIn("powered=true", grid[tuple(lever)])
            self.assertEqual({grid[x, y, 0] for x in range(2, 5) for y in range(3, 6)},
                             {material})
            self.assertEqual(ports["initial_occupied"], len(grid))
            self.assertEqual(ports["size"], dimensions(grid))
            self.assertEqual(ports["size"], [7, 9, 1] if label == "56" else [8, 9, 1])
            heads = {p for p, s in grid.items() if s.startswith("piston_head[")}
            extended = {p for p, s in grid.items() if "extended=true" in s}
            self.assertEqual(len(heads), 3)
            targets = set()
            for x, y, z in extended:
                facing = grid[x, y, z].split("facing=")[1].split("]")[0]
                dx, dy = {"down": (0, -1), "west": (-1, 0)}[facing]
                pos = (x + dx, y + dy, z)
                self.assertIn("facing=" + facing, grid[pos])
                targets.add(pos)
            self.assertEqual(heads, targets)
            source_measure = self.manifest["designs"][label]["reported"]
            self.assertEqual(ports["placed"], len(grid) - len(heads))
            self.assertEqual(ports["placed"], source_measure["placed"])
            box = dimensions(set(grid) - {tuple(lever)})
            self.assertEqual(box, source_measure["dimensions"])
            self.assertEqual(math.prod(box), int(label))

    def test_refuse_unsupported_data(self):
        text = (HERE / "56/source.txt").read_text(encoding="utf-8")
        for mutation in (text.replace("east,powered=true", "east,powered=false"),
                         text + "entity: test\n", text + "  .L\n"):
            with self.assertRaises(ValueError):
                convert(mutation)

    def test_offsets(self):
        raw = (HERE / "offsets.json").read_bytes()
        # Calibrated by compiling extra_offsets(28) from the pinned Rust judge.
        self.assertEqual(sha256(raw).hexdigest(),
                         "35012688e5f181c7a6e0d37a28dd161505459faaac0ffb48366e2d9290b00920")
        offsets = json.loads(raw)
        self.assertEqual(len(set(map(tuple, offsets))), 32)
        self.assertEqual(offsets[:4], [[0, 0, 0], [-7, 3, 5], [5, -11, -6], [-3, 40, 2]])

    @unittest.skipUnless(os.environ.get("REDLAB_BIN"), "set REDLAB_BIN for file conversions")
    def test_interchange(self):
        cli = os.environ["REDLAB_BIN"]
        for label in self.manifest["designs"]:
            folder = HERE / label
            layout = folder / "layout.json"
            expected = blocks(read(layout))
            with TemporaryDirectory() as tmp:
                for fmt in ("schem", "litematic", "nbt"):
                    saved = folder / f"build.{fmt}"
                    generated = Path(tmp) / saved.name
                    subprocess.run([cli, "export", layout, generated], check=True,
                                   stdout=subprocess.DEVNULL)
                    for path in (saved, generated):
                        raw = json.loads(subprocess.check_output([cli, "import", path]))
                        self.assertEqual(raw["file_size"], dimensions(expected))
                        self.assertEqual(blocks(raw["fixture"]), expected)


if __name__ == "__main__":
    unittest.main()
