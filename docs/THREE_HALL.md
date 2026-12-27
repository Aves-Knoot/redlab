# Both imported 3×3 doors work in the hallway

**The 56-volume mechanism passed with its top lever and failed with a repeater aimed at the central piston from the side.** A [63-volume derivative](#powering-the-upper-row-through-one-face) passed with both inputs. With the original panels and lever, adding 72 smooth-stone blocks changed none of the 1,099,485 ordered Java events across the two designs and 32 offsets. There was no first differing write, notification, piston power sample or collision sample. The compact door's first measured failure occurs during initialization with the lever switched off and a repeater driving its support.

These are [imported Redstonepedia designs](REDSTONEPEDIA.md) and controlled derivatives, with the [original attribution and MIT license](../records/redstonepedia/manifest.json). They do not count as discoveries.

## Why the leaderboard says “no”

The pinned [Seamless table](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/LEADERBOARD.md#L205-L219) displays “no” for e78k and “yes” for satwire. The generator [reads two caches](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/crates/piston-door/src/leaderboard.rs#L697-L703). Its [lookup and rendering](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/crates/piston-door/src/leaderboard.rs#L513-L537) substitute an empty string for a missing property and print “no” unless the string begins with “yes”.

At this revision the [dynamic cache](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/archive/properties-dyn-v1.tsv) has one data row, for satwire. The [static cache](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/archive/properties-v1.tsv) has 1,851 rows and no `hallway=` key. The published files therefore cannot substantiate a measured e78k hallway failure. This finding concerns the archived revision and does not rule out other unarchived tests.

## Java 26.3 results

Each row covers **32 positions per material** in one orientation. Columns show successful positions. Times are worst stable game ticks to open and close, counting the tick of the indicated input as 1. The original payload is stone for e78k and vertical oak logs for satwire.

| Mechanism and input | Original | Quartz | From lever use | From repeater change |
|---|---:|---:|---:|---:|
| e78k, existing lever | 32/32 | 32/32 | 36 / 19 | — |
| e78k, repeater | 0/32 | 0/32 | Failed setup | Failed setup |
| satwire, existing lever | 32/32 | 32/32 | 15 / 15 | — |
| satwire, repeater | 32/32 | 32/32 | 16 / 16 | 15 / 15 |

The [archive](../evidence/three-hall.zip) contains all 256 trials. Java and TickWright agreed on all 3,494,772 ordered events and 262,592 piston power readings, including the failures. The 192 passing trials produced 576 successful complete cycles. The e78k direct opening still bounces. No observed write moved a hallway block and the server counted no entities at the sampled ticks.

**First failure.** With the e78k lever active, the three upper piston masks at local (2,7,0), (3,7,0), (4,7,0) are 4096, 2, 2048. When a north-side repeater powers the central piston, these become 0, 4, 0. The two outer pistons lose quasi-connectivity. At the first settled snapshot after 38 setup ticks, 18 cells differ from the intended starting state. Only (3,5,0) of the nine panels remains. All subsequent closes fail. Exact restoration of this **incorrect** starting grid does not count as a working door. Setup writes before the first settled snapshot were not recorded, so the exact first setup tick of divergence is unknown.

## Procedure and measurement

1. Reconstruct the [non-enclosed Java control](CONTROLS.md) at each offset. Respect the [source hallway geometry](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/crates/piston-door/src/properties_dyn.rs#L390-L448). The ring has 12 face-adjacent cells per layer at z = −3…3. The mechanism occupies all 12 in the center layer at some point during the first cycle. Fill the other 72 positions with smooth stone. Keep all 54 approach cells clear.
2. Preserve initial piston, observer and wire states. Paste raw states, reshape wires and send self-updates to the mechanism. No note block touches the added cells. Wait for idle. Operate the powered lever six times with ordinary game interactions at idle. The quartz trials replace the nine closed panels and three matching frame blocks, leaving other conductors alone.
3. In the [repeater variant](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/crates/piston-door/src/properties_dyn.rs#L571-L613), leave the built-in lever off. Drive its attachment at (3,7,0) or (6,8,0) from z = −1 through a delay-one repeater. The local test uses a second lever at z = −2 in place of the source's toggled redstone block. Count the repeater's output tick separately. The e78k rig rests on two existing surround blocks. Satwire needs two additional smooth-stone supports.
4. Check the front and rear approach, nine full panel cubes at closure, and an open passage with all twelve matching frame cells at rest. The two three-block runs of smooth stone on either side remain fixed. This checks opaque voxel coverage along the passage. It does not render angled player views, measure movement visibility, or certify Full Seamless. Entity samples at setup and every end of tick can miss within-tick transients.

### Volume accounting

The [§4.2 comparison](THREE_RECORDS.md) below is provisional. Remove only the original input device and the external test installation. Keep its attachment block, internal supports, and all moving panel and frame positions. Each box is bounded from the observed non-air writes and initial grid. With the original lever the unmodified air traces supply the control for excluding the surround. In the repeater test we also show the larger box that includes both devices, repeater and required supports.

| Mechanism | Provisional §4.2 | Project including built-in lever | With repeater rig | Entire installation |
|---|---|---|---|---|
| e78k | 7×8×1 = 56 | 7×9×1 = 63 | 7×9×3 = 189, failed | 7×9×7 = 441 |
| satwire | 7×9×1 = 63 | 8×9×1 = 72 | 8×9×3 = 216 | 8×9×7 = 504 |

These runs use pasted snapshots and a single repeater orientation. They leave player placement, alternative input sites, footstep disturbance, full angle visibility and restart stability in the enclosure untested. None of the results certifies a record.

## Powering the upper row through one face

The [additional Java 26.3 captures](../evidence/three-cap.zip) passed all **384 cycles** across 32 offsets, two materials and two input methods. Tickwright agreed on 1,916,544 ordered events and 231,808 piston power samples. Each trial restored its entire starting grid three times. Stable opening and closing took 36 and 19 game ticks from the electrical signal. From the external lever driving the repeater, the times were 37 and 20. The brief obstruction on opening persists.

The earlier repeater test fed the north face of a piston that normally has a lever on top. In the revised e78k variant a stone occupies that old lever position at (3,8,0). Either a wall lever or a delay-one repeater at (3,8,−1) powers the north face of that stone. The repeater test uses an external lever at (3,8,−2) and two smooth-stone supports. The piston assembly below the stone is unchanged.

The extra stone counts as wiring. It raises the provisional comparison from **56 to 63** (7×9×1). Including the wall lever gives 7×9×2. Including the remote test apparatus instead gives 7×9×3. Each test with its surrounding hallway spans 7×9×7. This experiment does not establish that a 56-volume design accepts repeater input.

The upper piston power masks at rest become 4096, 514 and 2048 with either input. The outer pair regain quasi-connectivity. The middle piston receives an extra power path compared with the original lever. The [regression test](../scripts/three_hall_test.py) compares every ordered block write below the new stone in the mechanism plane against the corresponding original lever run. Each transition is aligned to the input signal, allowing one extra game tick for the repeater. This comparison excludes notifications and power samples, which are checked separately between Java and the simulator for each fixture.

## Replay

The [script](../scripts/three_hall.py) regenerates fixtures from the existing [air archive](../evidence/controls.zip), checks each original Java trace hash and reruns the simulator. It stores differences and separate scores in `results.json`. The 64 expected negative cases must fail the setup and functional tests. A successful regression run does not promote them. In failed rows, a timing summary of −1 means the target was never reached.

```sh
python3 -B scripts/three_hall_test.py
python3 -B scripts/three_hall.py .runs/replay-three-hall --replay evidence/three-hall.zip
python3 -B scripts/three_hall.py .runs/replay-three-cap --variants cap quartzcap caprep quartzcaprep --replay evidence/three-cap.zip
```

Use the [project toolchain](../THIRD_PARTY.md), prebuilt `target/release/examples/control_trace` and fresh output directories. For new Java captures, replace `--replay evidence/three-hall.zip` with `--archive .runs/new-three-hall.zip`. Use `--limit 1` for an initial live check of just the first location.
