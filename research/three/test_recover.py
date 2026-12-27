"""Offline checks for the Redstonepedia satwire recovery experiment."""
import copy
import unittest

import recover


class RecoveryTests(unittest.TestCase):
    def test_slots_are_removed_before_completion(self):
        source = recover.source_grid()
        bare = recover.erase(source, 2)
        self.assertEqual(len(source) - len(bare), 2)
        self.assertTrue(all(tuple(b[:3]) not in recover.SLOTS for b in bare))
        self.assertEqual(recover.complete(bare, ['air', 'air']), bare)
        self.assertEqual(recover.complete(bare, ['e4+', 'e1+']), source)
        self.assertEqual(len(recover.PALETTE), 19)
        self.assertEqual(len(set(recover.PALETTE.values())), 19)

    def test_compare_masks_with_stationary_coordinates_and_reset(self):
        # Open for the first 17 ticks. A deliberate uncounted block at
        # the end must independently break exact reset.
        initial = [[x, y, 0, 'minecraft:oak_log[axis=y]']
                   for x in range(1, 6) for y in range(2, 7)
                   if not (x in (1, 5) and y in (2, 6))]
        entries = [dict(kind='set', tick=t, pos=[x, y, 0], state=b)
                   for t, b in [(1, 'minecraft:air'), (18, 'minecraft:oak_log[axis=y]')]
                   for x in range(2, 5) for y in range(3, 6)]
        fixture = {'ticks': 34, 'blocks': initial}
        target = {'probe': {'powers': [[[0, 0, 0, 0]]] * 35}, 'entries': entries}
        actual = {'initial': initial, 'powers': copy.deepcopy(target['probe']['powers']), 'entries': entries}
        self.assertTrue(recover.matches(recover.score(target, actual, fixture)))
        actual['powers'][18] = []
        verdict = recover.score(target, actual, fixture)
        self.assertFalse(recover.matches(verdict))
        self.assertEqual((verdict['power_misses'], verdict['first_miss']), (1, 18))
        actual['powers'] = target['probe']['powers']
        actual['entries'] = entries + [dict(kind='set', tick=34, pos=[6, 7, 0], state='minecraft:stone')]
        self.assertFalse(recover.score(target, actual, fixture)['endpoints'])


if __name__ == '__main__':
    unittest.main()
