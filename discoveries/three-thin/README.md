# Three-layer single-lever 3×3 piston door

Choose [Litematica](open.litematic), [Sponge](open.schem) or [structure NBT](open.nbt). The [block list](materials.json) and [layer drawings with the full palette](layers.json) describe the same 240 occupied cells. The exported Java 26.3 build spans **22×9×3**, including the lever, its support and a short hallway.

1. Start in a separate test world. Install the snapshot in its saved orientation with block updates suppressed. The door starts open.
2. Find the lever at **(21, 7, 1)**, attached to the east face of the stone at (20, 7, 1). Coordinates start at the minimum corner. The opening spans X = 2–4 and Y = 3–5 in the middle layer.
3. Switch on once to close and off once to open. Allow 96 game ticks after switching on and 120 after switching off to match the standard test. At 20 ticks per second those waits are 4.8 and 6 seconds.

The three-layer export includes a ring of 12 stones on each side of the mechanism. The extended hallway tests added another two rings in each direction. Keep the wiring side clear. The test server started with exact block states. Ordinary placement, survival construction, rotated copies and saved-world restarts have not been validated.

[Controller timing and verification](../../docs/THIN.md) · [Fixture generator](../../research/passive/thin.py)
