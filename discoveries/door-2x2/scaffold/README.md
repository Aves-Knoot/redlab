# A 2×2 door after removing the foundation

The [parent design](../README.md) adapts Schem-at's Nucleation door. Shift the four mechanism rows down by one and remove its four permanent footings. The remaining 20 blocks, including the lever, fit in **6×4×1**. The swept volume is 24 in free air. The [layout](layout.json) lists rows bottom first, with both sticky piston pairs facing inward. The [material table](materials.json) covers the finished mechanism. Construction also needs six temporary stone blocks under the bottom row.

[Build](build.schem) · [Litematic](build.litematic) · [Structure](build.nbt) · [Evidence](../../../evidence/door-scaffold.zip)

From the repository root, use a new output directory.

```sh
d=discoveries/door-2x2/scaffold
./redlab verify "$d/build.schem" "$d/protocol.json" .runs/scaffold --matrix
```

The test starts with the temporary foundation. The harness places the mechanism, removes the foundation and checks for air underneath before cycling. All 16 Java 26.3 trials passed 898 checks each over 12 cycles with ten game ticks between clicks. The simulator and server agreed on 512,864 ordered events in total per backend. The row below the aperture remains empty. The [later comparison](../../../docs/SOLID.md) covers two reloads and compares it with a permanent walkway. Long holds and physical player access remain open. The [matched public timing test](../../../docs/DOOR_COMPARISON.md) concerns the parent.
