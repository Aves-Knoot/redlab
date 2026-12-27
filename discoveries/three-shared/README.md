# Single-lever 3×3 door with a shared timer

The Java 26.3 snapshot starts **open**. The lever on the east face at **(23, 7, 3)** closes all nine panels when turned on and opens them when turned off. The opening spans X = 2–4 and Y = 3–5 at Z = 3. Coordinates start at the minimum corner of the 24×9×7 box.

- Choose [Litematica](open.litematic), [Sponge](open.schem) or [structure NBT](open.nbt). All three files round-tripped with the same 366 occupied positions and block states.
- The [materials list](materials.json) includes 60 repeaters and two comparators. The [layers](layers.json) give the directions, delays and six lever activations for three cycles.
- To reproduce the shorter schedule, switch on at game tick 1, off at tick 97, on at tick 217 and continue alternating 96 and 120 ticks between clicks.

Use a separate test world. The test harness installs the exact initial states with updates suppressed. An ordinary paste, survival construction, a cold restart or a rotation may behave differently. See [the timing and verification notes](../../docs/SHARED.md).
