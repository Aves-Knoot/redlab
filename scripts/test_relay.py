import json
import unittest
from zipfile import ZipFile
import relay_audit as audit
import reload


class Relay(unittest.TestCase):
    def setUp(self):
        with ZipFile(reload.ROOT / "evidence/relay-hall-60.zip") as z:
            self.protocol = json.loads(z.read("protocol.json"))
            self.fixture = json.loads(z.read("fixtures/relay_hall_60_1@r0.json"))
        self.layout = reload.read(audit.BUILD / "layout.json")

    def test_setup(self):
        grid = audit.candidate(audit.BUILD, self.protocol)
        self.assertEqual(len(grid), 188)
        reload.validate_stacks(self.fixture, self.protocol, self.layout, "relay")
        for t in audit.TRANSFORMS:
            self.assertEqual(len({audit.point(p, t) for p in audit.VOLUME}), 594)
        self.fixture["stimuli"][-1]["pos"][0] += 1
        with self.assertRaisesRegex(ValueError, "operating inputs"):
            reload.validate_stacks(self.fixture, self.protocol, self.layout, "relay")

    def test_hidden_obstruction(self):
        self.protocol["on"][0][2] = "air"
        with self.assertRaisesRegex(ValueError, "Unexpected protocol"):
            audit.candidate(audit.BUILD, self.protocol)
