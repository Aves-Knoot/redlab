import unittest
from prepare import controller, protocol


class Pulses(unittest.TestCase):
    def test_input_to_rear_wing_front(self):
        for hold in range(24, 65):
            for t in range(2 * hold):
                close = t < hold
                k = t % hold
                self.assertEqual(
                    controller(t, hold),
                    (
                        k < 8 if close else 8 <= k < 16,
                        close and k >= 8,
                        (2 <= k < 4 or k >= 10)
                        if close
                        else (10 <= k < 12 or 18 <= k < 20),
                    ),
                )
                self.assertEqual(controller(t - 2 * hold, hold), controller(t, hold))
        with self.assertRaises(ValueError):
            controller(0, 23)

    def test_targets(self):
        for hold in (28, 40):
            q = protocol(hold)
            self.assertEqual(len(q["steps"]), 2 * hold)
            self.assertEqual(sum(len(row[0]) for row in q["steps"]), 14)
            self.assertEqual(
                [len(q["steps"][i][1]) for i in [hold - 2, hold - 1, -2, -1]],
                [9, 9, 99, 99],
            )
            self.assertEqual(q["steps"][8][0], [q["inputs"][2], q["inputs"][0]])
