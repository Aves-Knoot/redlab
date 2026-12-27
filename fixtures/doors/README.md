# Single-lever 2×2 door experiments

These are manually specified research variants of the overhead wiring and opposed piston arrangement in [Schem-at's Nucleation benchmark](https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/crates/nucleation/examples/gen_benchmark_schematics/mechanical.rs#L62-L117). See the [upstream MIT notice](../nucleation/LICENSE). These fixtures provide controls for testing and minimization. They carry no independent discovery, novelty, seamlessness or record claim.

## Results from simulation

Every file is 6 × 4 × 1, volume 24. Each pair consists of an initial open Sponge schematic and a JSON test protocol. Each protocol toggles the lever at (2,3,0) every ten game ticks for four cycles. On closure it checks all four door blocks and extended pistons. On reopening it checks clear passage, returned blocks and retracted pistons. The checks sample settled endpoints, so a passing score alone cannot establish opening speed.

| Stem | Occupied at start | Sticky pistons | Passing matrix cases | Checks per case |
|---|---:|---:|---:|---:|
| `two_note` | 20 | 2 | 16/16 | 64 |
| `two_stepped` | 18 | 2 | 16/16 | 64 |
| `three_direct` | 19 | 3 | 8/16 | 72 |
| `three_delayed` | 19 | 3 | 16/16 | 72 |

Measured with Tickwright `5ad71da4b5449da3605185c91049beb7459fe28a` targeting Java 26.3, at origins (0,100,0) and (15,100,−1) with four rotations and their mirrors. These measurements use schematic pastes into air. Check official server traces, construction, surroundings and reloads separately.

## What changes

- **Two pistons.** Slime on the left and honey on the right carry ordinary stone blocks above them. In `two_note`, note blocks above the piston bases provide updates for quasi-connectivity. Replacing them with stone in that flat wiring layout failed all 16 cases. In `two_stepped`, the wire ends drop one block, allowing plain stone above the bases and saving two lintel blocks. Both designs expose moving sticky material at floor level. An ordinary solid floor or adjacent wall may be pulled along. Test any required floor or lining explicitly and count it when measuring a usable build.
- **Three pistons.** The left piston moves honey and the stone beneath it. Two right pistons move separate stone blocks. Slime in the lintel leaves the honey free to move. In `three_direct`, the orientations `r0`, `r90`, `mr180` and `mr270` each fail at both origins, with 64/72 checks matched. At tick 20 in `r0`, stone occupies (2,1,0) when the doorway should be clear. The delayed variant replaces the dust at (1,3,0) with a delay-1 repeater so the right side can retract first. Keep the failing direct variant to test directional sensitivity. Adjacent blocks can still interfere with the moving honey.

## Replay

From the project root, use a fresh output directory for each case. The direct variant should exit unsuccessfully under the full matrix.

```bash
case_name=three_delayed
cargo run --release --locked -- validate "fixtures/doors/$case_name.schem" \
  "fixtures/doors/$case_name.json" ".runs/$case_name" --matrix
```

## Independent 26.3 captures

All 64 orientation and location cases above were repeated in fresh GameTest worlds, one world per variant. The [paired event traces](../../evidence/door-variants.zip) match at order level, including all eight failures. This exercise verifies schematic initialization in air only. It does not establish that a floor, adjacent walls or a player-built version will work.
