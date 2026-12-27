"""Fast spot checks. Run records/composition.py for the full differential replay."""
import json
from unittest import TestCase
from zipfile import ZipFile

if __package__:
    from .composition import ARCHIVE, PAIRS, restore, score
else:
    from composition import ARCHIVE, PAIRS, restore, score


class CompositionTests(TestCase):
    def trial(self, side):
        name = f"paired_{side}_8_0@r0.json"
        with ZipFile(ARCHIVE) as archive:
            spec = json.loads(archive.read("traces.json"))["vanilla/" + name]
            with self.assertRaisesRegex(ValueError, "checksum"):
                restore(archive, dict(spec, suffix=""))
            trace = json.loads(restore(archive, spec))
            fixture = json.loads(archive.read("fixtures/" + name))
            protocol = json.loads(archive.read(side + "-8/protocol.json"))
        layout = json.loads((PAIRS / (side + ".json")).read_bytes())
        return trace, fixture, layout, protocol, side, "r0"

    def test_jam_and_repair(self):
        jam, jam_metrics = score(*self.trial("joined"))
        self.assertEqual(jam["matched"], 930)
        self.assertEqual(jam["first_failure"],
                         "tick 59, [1, 1, 0]: expected minecraft:smooth_stone, got minecraft:air")
        self.assertEqual(jam_metrics["remaining_3"], 12)
        fixed, fixed_metrics = score(*self.trial("repair"))
        self.assertEqual(fixed, dict(matched=1146, total=1146, first_failure=None))
        self.assertEqual(fixed_metrics["exact_resets"], 12)

    def test_wrong_schedule_and_hidden_block(self):
        trace, fixture, *rest = self.trial("left")
        fixture["stimuli"][-1]["tick"] += 1
        with self.assertRaisesRegex(ValueError, "input schedule"):
            score(trace, fixture, *rest)
        fixture["stimuli"][-1]["tick"] -= 1
        for raw in ("minecraft:stone", "minecraft:air"):
            trace["entries"].append(dict(tick=trace["ticks"], kind="set",
                                         pos=[2, 1, 1], state=raw))
        with self.assertRaisesRegex(ValueError, "out of bounds"):
            score(trace, fixture, *rest)
