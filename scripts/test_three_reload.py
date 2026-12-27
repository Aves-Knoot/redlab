"""Offline checks for vertical support cleanup, repeater setup and captured restarts."""
from hashlib import sha256
import json
import unittest
from zipfile import ZipFile

import plain_audit as audit
import reload


BUILD = reload.ROOT / "discoveries/plain-3x3"
EVIDENCE = reload.ROOT / "evidence/three-reload.zip"


def fixture(bundle, stage):
    period = 28 if stage == "unpowered" else 20
    return json.loads(bundle.read(f"{stage}/fixtures/plain_three_{period}_1@r0.json"))


class ThreeReload(unittest.TestCase):
    def setUp(self):
        with ZipFile(EVIDENCE) as bundle:
            self.plan = fixture(bundle, "place")
            second = fixture(bundle, "powered")
        self.actions = self.plan["stimuli"]
        self.actions.extend(dict(a, tick=a["tick"] + self.plan["ticks"]) for a in second["stimuli"])
        self.plan["ticks"] += second["ticks"]
        self.protocol = reload.read(BUILD / "interval-20.json")
        self.layout = reload.read(BUILD / "layout.json")

    def validate(self):
        reload.validate_stacks(self.plan, self.protocol, self.layout)

    def test_vertical_cleanup_and_repeater_adjustments(self):
        self.validate()
        removed = [a for a in self.actions if a["action"] == "destroy"]
        self.assertEqual(sum(a["pos"][1] > 0 for a in removed), 87)
        self.assertEqual(len(removed), 115)
        self.assertEqual([a["pos"] for a in self.actions if a["action"] == "use" and a["tick"] < 440],
                         [[4, 9, 1], [1, 9, 2]])

    def test_cleanup_cannot_remove_a_mechanism(self):
        removal = next(a for a in self.actions if a["action"] == "destroy")
        removal["pos"] = [5, 9, 2]
        with self.assertRaisesRegex(ValueError, "Illegal construction"):
            self.validate()

    def test_missing_vertical_cleanup(self):
        removal = next(a for a in self.actions if a["action"] == "destroy" and a["pos"][1])
        self.actions.remove(removal)
        for i, action in enumerate(self.actions[:-24], 1):
            action["tick"] = i
        with self.assertRaisesRegex(ValueError, "support cleanup"):
            self.validate()

    def test_repeater_delay_must_match_schematic(self):
        for k, v in self.layout["palette"].items():
            if v.startswith("minecraft:repeater[delay=2"):
                self.layout["palette"][k] = v.replace("delay=2", "delay=3")
        with self.assertRaisesRegex(ValueError, "Missing repeater"):
            self.validate()

    def test_early_lever_input(self):
        next(a for a in self.actions if a["action"] == "use")["pos"] = [5, 9, 2]
        with self.assertRaisesRegex(ValueError, "Unexpected setup use"):
            self.validate()

    def test_only_lever_uses_after_reload(self):
        with ZipFile(EVIDENCE) as bundle:
            for stage, count, period in (("powered", 21, 20), ("unpowered", 24, 28)):
                f = fixture(bundle, stage)
                self.assertEqual(f["blocks"], [])
                self.assertEqual(f["ticks"], count * period)
                self.assertEqual(f["stimuli"], [dict(tick=1 + i*period, action="use", pos=[5, 9, 2])
                                                 for i in range(count)])

    def test_restarted_passage_and_reset_times(self):
        # Rebuild the two complete timelines from actual block writes. Each fresh JVM's
        # initial grid must exactly equal the preceding JVM's final block states.
        layout = audit.candidate(BUILD, dict(self.protocol, before=[]))
        base = {tuple(b[:3]): b[3] for b in self.plan["blocks"]}
        current = base.copy()
        actions = {}
        with ZipFile(EVIDENCE) as bundle:
            for stage in ("place", "powered", "unpowered"):
                f = fixture(bundle, stage)
                data = bundle.read(f"{stage}/vanilla/{f['id']}.json")
                _, _, writes = audit.trace(data, "vanilla", f, current)
                actions[stage] = writes
                if stage == "unpowered":
                    restored = current.copy()
                for _, pos, state, _ in writes:
                    if state == audit.AIR:
                        current.pop(pos, None)
                    else:
                        current[pos] = state
        self.assertEqual(current, restored)
        first = actions["place"] + [(t+500, *e) for t, *e in actions["powered"]]
        # Offset only the tick labels to give the scorer its usual origin.
        second = [(t+audit.WARM, *e) for t, *e in actions["unpowered"]]
        for grid, period, writes in ((base, 20, first), (restored, 28, second)):
            swept, timing = audit.replay(grid, layout, "r0", period, writes)
            self.assertEqual(swept, 108)
            self.assertEqual(timing["closure", 7], 12)
            self.assertEqual(timing["aperture", 8], 12)
            self.assertEqual(timing["reset", 10], 12)

    def test_evidence_identity(self):
        with ZipFile(EVIDENCE) as bundle:
            hashes = json.loads(bundle.read("sha256.json"))
            self.assertEqual(set(hashes), set(bundle.namelist()) - {"sha256.json"})
            for name, expected in hashes.items():
                self.assertEqual(sha256(bundle.read(name)).hexdigest(), expected)
            report = json.loads(bundle.read("summary.json"))
            for name, digest in report["designs"]["three"].items():
                self.assertEqual(reload.digest(BUILD / name), digest)
            door = [r for r in report["captures"] if r["case"] == "three"]
            self.assertEqual([r["initial_blocks"] for r in door], [28, 100, 93])
            self.assertEqual([r["final_blocks"] for r in door], [100, 93, 93])
            self.assertEqual([r["restored"] for r in door], [None, True, True])
            self.assertTrue(report["passed"] and all(r["ordered_match"] for r in door))


if __name__ == "__main__":
    unittest.main()
