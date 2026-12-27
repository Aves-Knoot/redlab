# Single-layer 3×3 diagnostics

These two independent, hand-routed experiments test a controlled stone handoff. A timed script switches **several levers**, sometimes on the same tick. Neither rig can yet be used as a single-input door. The [single-input folded doors](../../docs/FOLDED.md) are a separate experiment.

| Rig | Full box | Initially occupied | Levers | Clicks per cycle | Simulator trials | Matched checks |
|---|---|---:|---:|---:|---:|---:|
| [Four controls](four/layout.json) | 9×10×1 | 38 | 4 | 16 | 16/16 | 14,128 |
| [Three controls](three/layout.json) | 9×11×1 | 52 | 3 | 14 | 16/16 | 14,848 |

## Provenance

Both diagnostics were designed by the search workstream on 2026-12-27 using the existing project's two-stage downward piston timing and the familiar sticky-piston trick of dropping a pushed block with a short pulse. They are engineering prototypes developed by reasoning and simulator trials. The [prior mechanical study](../../docs/THREE.md) and parallel 7×7 actuator plans informed the choice to test lateral loading at the ceiling. The project had already reviewed the [Redstonepedia controls](../../docs/REDSTONEPEDIA.md), which also use retractable stone panels. Neither diagnostic imports a source schematic, circuit or trigger sequence. No claim of an unprecedented mechanism or human record follows.

The four-control version was built first. The three-control version reroutes that prototype's signals, adds one row below it and drops the right-hand lever. Both layouts were authored as local coordinate maps. Dust connections were read at the end of simulated item placement, then fixed in the supplied layouts and checked during a new matrix run. The archived [three-control](three/protocol.json) and [four-control](four/protocol.json) protocols are the exact machine inputs to replay.

## What the controls do

The rear top lever pushes the front downward piston into position. A two-game-tick front pulse drops stone in the center of the opening. After the rear piston retracts, the left lever powers a lamp. The horizontal observer sends a brief pulse to the side feeder and releases a second lintel block into the center column. The front piston holds that block in the upper center cell. Opening retrieves this second block, then extends and retracts the top stages to pull the original center panel home.

Both rigs share the left input between the three left pistons, the lamp and the bottom lift. In the four-control rig the right input directly serves the opposite wing. The three-control rig extends the lower dust staircase underneath the bottom lift and across to the lowest right piston. The upper two right pistons share the front top signal. Their additional motion during the sequence is allowed. The comparison is about the number of required inputs and eventual reset.

Coordinates are zero-based and all components have Z = 0. In the four-control rig the 3×3 aperture occupies X = 3–5 and Y = 3–5. In the three-control rig it moves up one row. The twelve stone frame cells surround those openings when reset.

| Lever | Four controls (X,Y) | Three controls (X,Y) | Toggle ticks within a cycle |
|---|---|---|---|
| Rear | (4,9) | (4,10) | 1, 12, 44, 56 |
| Front | (5,7) | (5,8) | 6, 8, 22, 34, 48, 52, 60, 64 |
| Left | (0,5) | (0,6) | 16, 34 |
| Right | (8,5) | Absent | 1, 34 |

## Verification scope

The checks use TickWright targeting Java 26.3. After 140 warmup ticks with placement and removal of scaffolding, require the complete initial layout. Each of four 75-tick cycles checks all nine stone cells on ticks 30 through 33, then checks every cell against the initial layout at tick 75. Other sampled ticks check a fixed stone beside the feeder. These endpoint checks allow intermediate bounce and do not establish physical reach or a manual operating procedure.

The archived [three-control](three/matrix.json) and [four-control](four/matrix.json) results are **simulator only**. Each covers the eight transforms at (0, 100, 0) and (15, 100, −1). The separate [three-control Java archive](../../evidence/planar-three.zip) and [four-control Java archive](../../evidence/planar-four.zip) each match all sixteen trials and all ordered events in the corresponding server run. That gives 64 cycles per design. Both require several timed switches. The fixtures use a single input schedule per design and have no reload coverage.

Run in the repository root with fresh output paths.

```sh
for rig in three four
do
  path="research/folded/$rig"
  cargo run --release --locked -j 1 -- validate "$path/layout.json" "$path/protocol.json" ".runs/planar-$rig" --matrix
done
```
