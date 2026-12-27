# One lever for the sliding-floor 3×3

**Experimental Java 26.3 build.** One lever opens the passage and a second use of the same lever closes it. The version here passed six full cycles with stone walls. In three separate tests, an unrelated lever activated a sensor and displaced the bottom-left panel. Its 24×10×29 box occupies 6,960 cells. Both the size and the disturbance failure rule it out for the [record campaign](../../docs/THREE_RECORDS.md).

[Download Litematica](closed.litematic) · [Sponge](closed.schem) · [Structure](closed.nbt) · [Layers and exact states](layers.json) · [Materials](materials.json) · [Verification report](../../docs/SEQUENCER.md)

## Inspect the test build

- The files contain a **closed** snapshot. The structure starts with some pistons extended. The test harness installs exact states, updates neighbor shapes and settles the grid before toggling the lever. An ordinary paste or building from the item list can give different starting states. Survival assembly and world reloads are untested.
- Relative to the minimum corner, the lever is at (10,6,0) on the west side of a stone block. The 3×3 panels span x = 4…6, y = 4…6 at z = 0. The stone passage continues toward positive Z.
- The Java tests used one action at the start of each transition. They waited 240 game ticks before closing and 224 before reopening, with an additional 32 ticks per transition in the second test. A walkable opening can precede the end of internal activity.
- Keep vibration sources away during testing. In Java, even toggling an electrically isolated lever at (1,4,2), (9,3,3) or (8,3,4) in the closed state left a hole at (4,4,0). Ordinary player use still needs separate testing.

The exported state contains 1,034 occupied positions, including piston heads. The material list gives item counts. All three files were reimported and compared cell by cell with the captured fixture.
