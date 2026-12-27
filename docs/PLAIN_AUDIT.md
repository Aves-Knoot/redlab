# Independent audit of the upright stone 3×3

The [assembled prototype](../discoveries/plain-3x3/layout.json) closed its nine-stone face in **7 game ticks**. After the reverse click the entire passage cleared in **8 game ticks** and the stone frame and original block states returned in **10**. These times held for all 384 cycles in the two archived Java 26.3 runs. Count the tick of the lever use as tick 1. Each time marks the start of the final uninterrupted hold through the next click or trace end.

**The two sides differ.** At closure the front face is solid stone. Six adhesive blocks occupy the rear approach. The two side jambs retain six stone blocks, the lower rim contains three piston heads and the upper rim is empty. This door fails a rule requiring clear approaches on both sides while closed. When open, all 12 non-corner frame cells are stone. This is a functional plain-panel assembly with no seamlessness or record claim.

| Capture | Cases | Cycles | Ordered events | Block writes | Protocol checks per backend |
|---|---:|---:|---:|---:|---:|
| [20 ticks between uses](../evidence/plain20.zip) | 16 | 192 | 2,424,688 | 79,680 | 56,512 |
| [28 ticks between uses](../evidence/plain28.zip) | 16 | 192 | 2,424,688 | 79,680 | 56,512 |

Event counts include construction. Each pair of identical Java and Tickwright event streams counts once. The audit checks the reported protocol scores separately from its own per-tick measurements. Each capture covers the four quarter-turns with and without prior reflection of the X axis at origins (0, 100, 0) and (15, 100, −1). This audit concerns the one-honey-column prototype. The [generator's top-ranked route](THREE_GENERATOR.md) uses two honey columns and needs its own evidence.

## Geometry and state

The [7×9×4 layout](../discoveries/plain-3x3/layout.json) has volume 252 and [93 occupied cells](../discoveries/plain-3x3/materials.json) at rest, including the lever. Seven additional piston heads make 100 occupied cells at settled closure. The union of positions receiving non-air states during operation, including the resting grid and intermediate writes, contains 108 cells. The temporary stone scaffold adds one layer during construction. No observed operating write enters that layer or leaves the declared bounds.

In untransformed, zero-based layout coordinates, the panel occupies x and y from 2 through 4 at z = 3. The audit follows all nine panel cells and the 54 cells along their approach rays at z = 0–2 and 4–6. The closed backing occupies y = 3–4, z = 2 with honey at x = 2 and slime at x = 3–4. The captured three-block margin covers the entire passage in each transform. Clear means exact air. The audit independently reconstructs the rotated geometry and checks exact equality of the 93-cell resting grid, including block properties and absence of extra blocks. Each subsequent closed grid must match the first closed grid in its run.

## Evidence and replay

From the repository root, run the [standalone audit](../scripts/plain_audit.py) with Python 3.12 or later.

```bash
python3 scripts/plain_audit.py evidence/plain20.zip evidence/plain28.zip
```

The script reads one trace at a time and decodes bounded batches of events. It uses one process and launches no JVM. It checks member hashes, matrix coverage, the archived schematic against the [saved schematic](../discoveries/plain-3x3/build.schem), and both protocols against the saved [20-tick](../discoveries/plain-3x3/interval-20.json) and [28-tick](../discoveries/plain-3x3/interval-28.json) inputs. The serialized protocols make the default empty `before` list explicit. The shared schematic's SHA-256 is `1da7f0416f2931e68d15fca88477606fb5df02f0744afc9e68b965602dc180e5`.

Each trace starts with 28 stone scaffold cells. The input script uses 180 placements, 115 removals and two setup interactions, followed by a resting-grid check at tick 440. Exactly 24 scheduled lever uses drive 12 complete cycles. The audit hashes the complete ordered event arrays including phases and replays each backend's block writes separately. Archive integrity and a matching finite replay establish the behavior observed here. They leave survival reachability, restart behavior, transient entities and other timings or locations untested by this audit.
