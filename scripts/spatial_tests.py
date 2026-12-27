"""Offline checks for transformed coordinates and independent derivative inputs."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import spatial as s


class SpatialTests(unittest.TestCase):
    def test_direction_and_shape(self):
        self.assertEqual(s.pos([7, 8, 0], [8, 9, 1], "mr90"), [0, 8, 0])
        text = "minecraft:lever[face=wall,facing=east,powered=true]"
        self.assertIn("facing=north", s.state(text, "mr90"))
        connection = "minecraft:redstone_wire[east=up,north=side,power=9,south=none,west=none]"
        self.assertEqual(s.state(connection, "mr90"),
                         "minecraft:redstone_wire[east=side,north=up,power=9,south=none,west=none]")
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            s.state("minecraft:oak_stairs[facing=east,shape=inner_left]", "mr90")

    def test_custom_geometry(self):
        fixture, ports, _ = s.sources(None, None)["rp63"]
        custom = dict(door=ports["door"], lever=ports["lever"],
                      blocks=fixture["blocks"], size=fixture["size"])
        with TemporaryDirectory() as t:
            temp = Path(t)
            path = temp / "derivative.json"
            s.dump(path, custom)
            cases = s.prepare(temp / "fixtures", path)
            self.assertEqual(len(cases), 32)
            for _, f, _, _ in cases.values():
                door = set()
                for x, y, z, block in f["blocks"]:
                    if block == ports["door_state"]:
                        door.add((x, y, z))
                lo, hi = f["low"], f["high"]
                axis = 0 if f["size"][0] == 1 else 2
                in_ray = {p for p in door if all(a <= b <= c for a, b, c in zip(lo, p, hi))}
                self.assertEqual(len(in_ray), 9)
                self.assertEqual({p[axis] for p in in_ray}, {0})
                self.assertEqual(hi[axis] - lo[axis], 6)
            custom["door"] = [2, 3, 1]
            s.dump(path, custom)
            with self.assertRaises(ValueError):
                s.prepare(temp / "bad", path)

    def test_perpendicular_broadcast(self):
        with ZipFile(s.c.ROOT / "evidence/spatial.zip") as z:
            key = "rp63_p1_h59@mr90"
            rep = json.loads(z.read("representatives.json"))[key]
            trace = json.loads(z.read("vanilla/" + rep + ".json"))
            f = json.loads(z.read("fixtures/" + key + ".json"))
        self.assertTrue(s.broadcasts(f, trace))
        trace["entries"] = [e for e in trace["entries"] if not
                            (e["kind"] == "neighbor" and e["phase"] == "input"
                             and e["tick"] == 1 and e["pos"] == [0, 8, 2])]
        self.assertFalse(s.broadcasts(f, trace))


if __name__ == "__main__":
    unittest.main()
