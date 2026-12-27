# Single-lever 3×3 door for Java 26.3

The snapshot starts **open** with the lever off. One click closes all nine panels. The next click reopens the passage. The controller uses four comparators in subtraction mode and no vibration sensors. The entire build occupies a 24×9×13 box. It remains far larger than the [competitive target](https://github.com/Aves-Knoot/redlab/blob/main/docs/THREE_RECORDS.md).

## Inspect the build

- [Litematica](open.litematic), [Sponge schematic](open.schem) and [structure](open.nbt) contain the same 571 occupied positions. Each file was imported again and compared at every position, including orientations and component states.
- [Materials](materials.json) lists the quantities in the open snapshot. The [layer file](layers.json) gives every block state and the six lever uses in the first three-cycle test.
- The lever sits at **(22, 8, 4)** relative to the minimum corner. The door occupies X = 2–4, Y = 3–5 at Z = 4. The passage follows the Z axis.
- To follow the short test, switch on at tick 1, off at tick 97 and on again at tick 217. Allow 96 game ticks for each close and 120 for each opening. These waits include a safety margin.

The server placed exact initial states with updates suppressed before testing. Ordinary pastes, survival placement order, restart behavior and other orientations remain unverified. Use a separate test world. The [experiment notes](https://github.com/Aves-Knoot/redlab/blob/main/docs/RELEASE.md) distinguish the exported layout from the disturbance and repeater trials.
