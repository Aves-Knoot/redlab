"""Small controls for the targeted audit. Full replay is records/negative/check.py."""
import unittest
from zipfile import ZipFile

from .check import (EVIDENCE, blocked_at_open, control, location,
                    remove_first_notification, shot, sightline, witness)


class SightlineTests(unittest.TestCase):
    def test_real_two_sided_failure(self):
        result, = sightline(intervals=(20,), indices=(0,))
        self.assertEqual(result["reason"], "blocked_rear_sightline")
        self.assertEqual((result["rear_blocked"], result["open_clear"]), (12, 12))


class NegativeTests(unittest.TestCase):
    def setUp(self):
        with ZipFile(EVIDENCE / "controls.zip") as archive:
            self.t = shot(archive, "63", 0)
        self.counted = control.declared_cells("63")

    def test_actual_and_skipped_notification(self):
        self.assertEqual(witness(self.t, "63", self.counted), "pass")
        remove_first_notification(self.t, (6, 8, 0))
        self.assertEqual(control.audit(self.t, "63", self.counted), "pass")
        self.assertEqual(witness(self.t, "63", self.counted), "first_support_notification_missing")
        self.t.pop("levels")
        self.assertEqual(witness(self.t, "63", self.counted), "untested")

    def test_equal_size_but_unaccounted_support(self):
        changed = self.counted - {(6, 8, 0)} | {(0, 8, 0)}
        self.assertEqual(len(changed), len(self.counted))
        self.assertEqual(witness(self.t, "63", changed), "uncounted_support")

    def test_obstruct_one_position(self):
        blocked_at_open(self.t)
        self.assertEqual(witness(self.t, "63", self.counted), "open_aperture_blocked")

    def test_only_one_success_requires_complete_matrix(self):
        rows = [(p, "open_aperture_blocked" if i else "pass") for i, p in enumerate(control.OFFSETS)]
        self.assertTrue(location(rows)["only_one_offset"])
        self.assertFalse(location(rows[:-1])["only_one_offset"])
        self.assertEqual(location(rows[:-1])["status"], "fail")
        self.assertEqual(location(rows[:1])["status"], "untested")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            location(rows[:1]*32)
