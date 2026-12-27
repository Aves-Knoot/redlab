# Solid 2×2 doors on Java 26.3

**The two free-air builds matched the published benchmark.** Adding a permanent stone floor increased the operating volume from 24 to 30 while preserving the 1-tick opening and 3-tick closing times. Only the floor variant presented a complete eight-block stone frame when open. These are replications and adaptations of known designs.

| Mechanism | Swept box | Placed blocks | Cleared / closed | Idle after opening / closing | Ordered events |
|---|---|---:|---:|---:|---:|
| [Redstonepedia classic6](../records/redstonepedia/24/source.txt) | 6×4×1 | 20 | 1 / 3 | 3 / 3 | 251,475 |
| [Scaffold adaptation](../discoveries/door-2x2/scaffold/build.schem) | 6×4×1 | 20 | 1 / 3 | 3 / 3 | 251,673 |
| [Stone floor adaptation](../discoveries/door-2x2/floor/build.schem) | 6×5×1 | 26 | 1 / 3 | 3 / 3 | 251,673 |

Times are worst game ticks across 32 positions and three cycles at each. Each test starts closed and counts the input tick as 1. Each mechanism includes one lever, every permanent support and all space swept by moving blocks. Heads count towards occupied cells, with four additional cells at closed rest. Excluding the lever leaves every box unchanged. Temporary construction blocks are removed before measurement.

## Comparison and evidence

The [source review](NEXT_TARGETS.md) pins the clk-item design, credited to Redstonepedia, at revision [f0f452e](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-2x2/archive/classic6-20b.txt). The [MIT notice](../records/redstonepedia/LICENSE) covers this fixture. The two adaptations descend from the [Nucleation door](DOOR_COMPARISON.md). The scaffold build uses smooth stone panels. The floor adaptation uses stone for all panels and inserts two missing walkway blocks into the 30-volume parent.

1. **Reach the closed states.** Start open using normal item actions, remove temporary supports, then click the lever. The [classic6 construction](../evidence/classic-build.zip), [scaffold construction](../evidence/door-scaffold.zip) and [floor construction](../evidence/floor-build.zip) each passed 16 trials at two positions with four rotations and their reflections, twelve cycles per trial. The retracted [classic6 schematic](../records/redstonepedia/24/build.schem) starts with its lever off. The [raw file](../records/redstonepedia/24/source.txt) has a powered lever and five unpowered wires. After wire updates those wires carried levels 11 through 15 and the complete state matched the separately built door.
2. **Measure the same clearance and reset predicates.** The [comparison archive](../evidence/solid.zip) covers 96 trials in one orientation. At each of the [32 positions](../records/redstonepedia/offsets.json), the published design starts from its raw text and the adaptations start from their constructed closed states. A native collision check covers 28 passage cells, including three blocks of approach on each side. All three doors cleared the entire region, closed with four identical panels and restored their complete block states in all 288 cycles. The floor remained fixed throughout. Moving the declared opening forward by one block correctly failed initial closure in all 96 offline negative checks. Java and Tickwright agreed on all 754,821 ordered events and 4,992 piston power samples. The server determined idle times for both engines. Each design showed seven different event sequences across the positions.
3. **Reload separately.** The [classic6](../evidence/classic-reload.zip) and [scaffold](../evidence/scaffold-reload.zip) tests each restart the server twice, once powered and once unpowered, without rebuilding the door. Both passed 24 cycles per design using 10- and 14-tick holds at a chunk edge. Each passed 1,762 checks, with 63,501 and 63,590 matching events respectively.

These tests sample entity counts at rest and endpoints. They leave transient entities, physical player access, arbitrary timing, enclosed hallways and the floor variant's restart behavior open. The permanent floor is a project variant. The eight-cycle external hallway test and its zero-time convention remain separate work. No community ranking follows from these measurements.

## Reproduce

Run from the project root using fresh destinations. Omit the replay flags for fresh local server captures.

```sh
python3 scripts/solid.py .runs/solid --replay evidence/solid.zip
python3 scripts/reload.py .runs/reload-classic --solid records/redstonepedia/24 --replay evidence/classic-reload.zip
python3 scripts/reload.py .runs/reload-scaffold --solid discoveries/door-2x2/scaffold --replay evidence/scaffold-reload.zip
for d in records/redstonepedia/24 discoveries/door-2x2/scaffold discoveries/door-2x2/floor; do
    ./redlab verify "$d/build.schem" "$d/protocol.json" ".runs/placed-${d##*/}" --matrix
done
```
