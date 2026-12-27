# A two-cart gold plate with a ten-tick step

**One lever click lowers two carts and produces strength 1, then 2. One more click raises both and resets the plate to 0.** In Java 26.3, 56 of 104 fixtures delivered this sequence five times each, including eight fixtures with a two-dust readout. The 48 other fixtures tested shorter timing, missing or misaligned carts, an iron plate and a smaller design that fed power back to the pistons.

This is a local component experiment for the entity-allowed branch. It uses two ordinary empty minecarts, no players as weights, no entity replacement and no cart intervention after placement. It has no integrated 3×3 door, restart test, survival build demonstration, minimum-size proof or record claim.

## Using the output

Start with the lever on. At tick T turn it off, wait H game ticks, then turn it on and wait another H before repeating. The transition from 1 to 2 needs no further action. The observed sequence depends on the plate's ten-tick recheck.

| H in game ticks | Strength 1 | Strength 2 | Back to 0 | Java runs with five full cycles |
|---:|---:|---:|---:|---:|
| 15 | T + 7 | skipped | T + 17 | 0/8 |
| 17 | T + 7 | T + 17 | T + 27 | 8/8 |
| 23 | T + 7 | T + 17 | T + 27 | 8/8 |
| 37 | T + 7 | T + 17 | T + 47 | 8/8 |

The first rise occurs during entity ticking. By that tick's final sample both carts have descended into the sensing region. The plate remains at 1 until it samples both during the scheduled block tick ten ticks later. Reversing the order in which the carts were placed gave the same signal. With H = 17 the recheck occurs on the lifting click's tick, before piston movement. **H = 23** leaves six ticks at strength 2 before that click and was used for the loaded trials. H = 16 was not tested.

For example, in `plate_load_0_23@r0` the lever is released at tick 57 and reactivated at 80. At tick 64 the plate reads 1, the first dust reads 1 and the second reads 0. At tick 74 they read 2, 2 and 1. At tick 84 all read 0. This separates the two edges electrically. Latency to a downstream piston or door has not been measured.

## Construction

Coordinates refer to the unrotated side-lever fixture, x east, y up and z south. The table shows the raised state in the z = 0 plane.

| y | x = 0 | x = 1 | x = 2 |
|---|---|---|---|
| 4 | Cart above stone | Clear | Cart above stone |
| 3 | Stone | Light weighted pressure plate | Stone |
| 2 | Sticky piston head | Glass | Sticky piston head |
| 1 | Sticky piston facing up | Stone | Sticky piston facing up |

The lever occupies (1,1,1) on the south face of the stone at (1,1,0). The core has eight permanent placed blocks including the lever and ten occupied cells with both piston heads extended. The block sweep fits 3×3×2. Reserve **3×4×2 including the carts**. Their centers are offset toward the south side, so their bodies extend into z = 1. The loaded fixture adds stones at (1,2,1) and (1,2,2) with dust on top of each, giving 12 placed blocks and 3×4×3 clearance. Leave room for the carts above the elevators. Extra entities, neighboring components or a player's presence near the plate may alter the result.

1. On a temporary row of three stones at y = 0, build the y = 1 row. With the pistons down, put one stone atop each and glass between these at (1,2,0).
2. Temporarily add stones at (0,2,1) and (2,2,1). Place rails at y = 3 in this x,z order, (0,1), (2,1), (1,0), (0,0), (2,0). The last two rails form south-east and south-west bends.
3. Place a minecart item on each bend. The bends center them at (0.75,3.0625,0.75) and (2.25,3.0625,0.75). Break the two bends, the central rail, the two remaining rails, then the two temporary supports and the bed. The stationary carts settle at y = 3.
4. Attach the lever and turn it on to raise both carts. Put the gold plate on the glass. For the loaded design add the two stones and dust. In the capture all construction is done by tick 37. The first measured release is at 57.

The [fixture generator](../research/plate/plate.py) records every click face, hit and item. Java begins with only the temporary bed. Its synthetic creative player uses ordinary placement rules with ideal access and scripted removal without drops. Nothing forces the curves, sets cart positions or writes a powered plate state in Java. Only lever clicks occur during the measured cycles. This establishes placement mechanics under controlled access. Reach, inventory management, pickup, boarding, player collision and reloading remain untested.

## Controls and evidence

Every row below used H = 23, four headings, two origins and five cycles. The main timing series above used the same four headings and both origins (4,100,4) and (14,110,14). The latter crosses chunk and vertical section boundaries. All 104 cases ran in one Java GameTest server.

| Change to the core | Complete Java runs | Observation |
|---|---:|---|
| Two dust load | 8/8 | Only the second edge reaches the far dust |
| Reverse cart placement order | 8/8 | Both edges preserved |
| Lever under the central stone | 8/8 | Same timing, needs space below |
| Stone replacing the glass | 8/8 | Same timing |
| No carts | 0/8 | No signal |
| One cart | 0/8 | Peaks at 1 |
| Straight starting rails | 0/8 | Centered carts miss the plate |
| Heavy weighted plate | 0/8 | Two carts still yield 1 |
| Remove the two elevator stones and lower the plate | 0/8 | At T + 8 both pistons re-extend before the lever click. Power falls to 0 at T + 17 |

The [archive](../research/plate/evidence.zip) contains all fixtures, traces, unsupported results, per-case scores and SHA-256 digests. The checker tracks lever edges, piston events, pressure-plate levels and phases, dust power, sampled output, occupied cells, cart identity and exact position and velocity at both ends of each cycle. The complete raised grid must recur after every cycle. The Java run captured 29,744 ticks, 285,080 ordered entries and 50,144 entity observations. Numeric server-local cart IDs are checked for continuity and omitted from cross-backend comparison.

**Tickwright coverage is partial.** The [cart runner](../research/cart/sim.rs) substitutes a cart spawn for minecart item placement. Even with that substitution, 96 fixtures reported unsupported plain rail bending. Of the eight straight-track controls four matched throughout. The other four first differ at tick 9 in the east-west layouts. Java initially writes an east-west rail where Tickwright writes north-south. Both traces and those failures are retained.

A separate prediction omits the temporary rails and starts each cart at its geometric offset at tick 17 or 18. For reversed creation order this also abstracts the order in which the two bends are removed. The comparison requires equal grids after tick 23. Across all 104 cases the subsequent 27,352 ticks, 255,648 ordered entries and 48,392 normalized cart samples matched. Each backend scored 56 passes. The first 23 ticks of each substituted prediction are outside that comparison. The Java captures retain the complete build phase.

## Replay

Use Python 3.12+ at the repository root with fresh run directories. The first two commands require no game or Rust build. The third regenerates the predictions using the locked runner. The last creates a fresh live archive using the [project toolchain](../THIRD_PARTY.md) and [existing cart harness](CART_RETURN.md#reproduction), with one JVM at a time, one active CPU and a 1,400 MiB heap cap.

```bash
python3 research/plate/test_plate.py
python3 research/plate/plate.py .runs/plate-check --replay research/plate/evidence.zip
python3 research/plate/plate.py .runs/plate-sim --replay research/plate/evidence.zip --simulate
python3 research/plate/plate.py .runs/plate-live --live --archive .runs/plate-live.zip
```
