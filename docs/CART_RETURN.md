# A one-cart relay that returns automatically

**The smallest working module in this study occupies 3×3×1 with seven blocks and one empty minecart.** It needs a precisely timed **one game tick** of input. A second layout accommodates 15- and 27-tick holds. Both returned the output stone, lever, pistons, rail and cart automatically for six cycles in Java 26.3. On the first return the cart settled about 0.01 block from its placement center. All subsequent sampled rests matched the first exactly. This qualifies as a reusable component after one conditioning cycle. Exact return to the original placement state fails.

This is a local follow-up to the [imported flat cart mechanism](CART.md). The input timing, return geometries, load, placements and tests here are new local experiments. No complete door, reload test, survival construction, independent replication or record comparison is claimed. Use only in entity-allowed research.

## Compact pulse relay

Fixture `cart_impulse_0_23@r0` uses x increasing east, y up, z = 0. Read each row from west to east. The operating bounds include every permanent support, the lever, the load and its destination. Temporary foundations at y = 0 are gone before use.

| y | x = 0 | x = 1 | x = 2 |
|---|---|---|---|
| 3 | Output destination, initially air | Stone load | Sticky piston facing west |
| 2 | P1 facing east, ordinary | Cart on stone, no rail | Flat detector rail |
| 1 | Lever on west face of next stone | Stone | Stone |

* Apply the input at (0,1,0). Switch the lever on at tick T and off at T + 1. The **one-tick duration** is necessary for this tested sequence. The harness executes the clicks on consecutive ticks. No pulse generator is included or costed. A two-tick pulse leaves the cart stranded.
* P1 moves the cart partly across the rail boundary at T. The detector reads 15 in the block-entity phase. The sticky output piston acts at +1. The cart moves back during P1 reversal and rests by +3. At +3 the load has arrived at (0,3,0). The detector remains high until its scheduled check at +20. The output retracts then, and stone is back at (1,3,0) by +22. Repetition periods of 23, 38 and 51 ticks worked. A 19-tick period merged pulses.
* Use the **stone's westward stroke** as the mechanical output. Leave the destination, entire cart lane and sticky head path clear. Preserve the two floor stones, in particular the rail support. Keep power sources clear of both pistons, including indirect and quasi-connectivity inputs. Adjacent pistons may react to the detector, powered support, lever or neighbor updates. Only the pictured one-stone load and empty surroundings were tested. Recheck attached loads, nearby pistons, accidental cart boarding, signal leakage and stroke order in the assembled mechanism.
* The compact fixture places three stones over a temporary three-stone bed. Place the ordinary piston over the west stone, then the detector over the east stone and a temporary unpowered powered rail between them. Place a minecart item on that temporary track and break the track. Place the sticky piston over the detector and attach stone on its west face. Remove the west floor stone under P1, attach the lever to the exposed west face of the central floor stone, then remove the temporary bed. See the [generated inputs](../research/cart_return/study.py) for exact item, look and hit data. Synthetic player placement uses ordinary item actions and ideal access. Scaffold destruction is scripted without drops.

In the east-facing fixture at origin (4,100,4), the cart starts at local (1.5,2,0.5). The sampled x coordinates at T through +3 are 2.0000000095, 1.4900000095, 1.5100000095 and 1.5100000095. The settled velocity is zero. The harness never removes, teleports or replaces the cart after placement.

## Alternative for held inputs

In `cart_clear_0_15@r0` the bottom row at y = 1 is lever, stone, stone, east-facing sticky piston, load, air. The row at y = 2 is ordinary east-facing piston, cart, ascending-east detector, stone, air, air. A temporary detector atop that last support shapes the incline during construction. The sticky piston takes power through the support beneath the detector and pushes from x = 4 to x = 5. The layout has eight placed blocks. Its block sweep is 6×2×1. **Reserve 6×3×1 with overhead clearance** because the cart base reaches y ≈ 2.547 on the incline and its body enters the layer above. The cart travels downhill before the input piston retracts. At 15 ticks high and 15 low the output returns at +22. At 27 high and 27 low it returns at +42.

## Evidence and counterexample

Each row covers four headings, two origins (4,100,4) and (14,110,14), and six attempted cycles per trial. The second location crosses a chunk boundary horizontally and a section boundary vertically. The one-block-thick layouts have no off-axis blocks. Reflections add no distinct block arrangement. No restart was exercised.

| Geometry and input | Java reusable | Tickwright reusable | Exact trace pairs |
|---|---:|---:|---:|
| Compact impulse, periods 23, 38, 51 | 24/24 | 24/24 | 24/24 |
| Ascending rail under sticky piston, impulse every 38 | 8/8 | 8/8 | 8/8 |
| Clear incline, holds 15, 27 | 16/16 | 16/16 | 16/16 |
| Cart omitted, both batches | 0/16 | 0/16 | 16/16 |
| Compact two-tick input or period 19 | 0/16 | 0/16 | 16/16 |
| Flat rail, hold 27 | 0/8 | 0/8 | 8/8 |
| Incline under sticky piston, holds 15, 27, 41 | 0/24 | 24/24 | 0/24 |
| Same with extra upper rail, hold 27 | 0/8 | 8/8 | 0/8 |
| Same without extra rail, hold 10 | 0/8 | 0/8 | 0/8 |

The [hashed archive](../research/cart_return/evidence.zip) preserves both batches, including failures. Across 36,592 Java ticks, 228,200 ordered entries and 30,656 entity samples, **88 of 128** trials matched exactly on ordered block activity and normalized cart observations. All 48 successful Java trials matched. The 40 divergent trials concern long inputs on a slope under the sticky piston. In `uphill_return_0_15@r0` the first cart difference occurs at tick 35, two ticks after activation. Java stops at x ≈ 2.4900 with zero velocity. Tickwright advances downhill to x ≈ 2.4847 with negative velocity. At tick 53 Java schedules another detector check while Tickwright clears the detector. The exact collision cause remains unresolved. The clear incline relocates the output piston and load as well as freeing headroom.

The [checker](../research/cart_return/study.py) scores the two traces separately. It checks the complete pre-input grid, in-bounds writes, lever and output timing, stone destinations, full grid after every cycle, cart identity, station proximity within 0.02 per axis, zero final motion and exact repetition of the six sampled rests. Java detector signal samples are checked against reconstructed states. The comparison omits server-global entity IDs and RNG metadata. Java uses the minecart item. Tickwright substitutes a spawn at the corresponding rail center. No intervention follows setup except lever clicks. This measures sampled physical state and block events. It does not certify hidden entity state, pending ticks after capture or save stability.

## Reproduction

Use Python 3.12+ at repository root. Offline replay regenerates fixtures and verifies the archive manifest and recomputed scores. Add `--simulate` to rebuild the [locked Rust runner](../research/cart/sim.rs) and require byte-identical simulator traces. Use a fresh directory each time.

```bash
python3 research/cart_return/test_return.py
python3 research/cart_return/study.py .runs/return-check --replay research/cart_return/evidence.zip
python3 research/cart_return/study.py .runs/return-sim --replay research/cart_return/evidence.zip --simulate
```

A live run uses the [existing observation harness](CART.md#repeat-locally) and [game toolchain](../THIRD_PARTY.md) for two consecutive batches, capped at two processors and 1,400 MiB heap per server. The original second batch logged all 72 captures. Its post-run count check initially expected 56. The corrected check counts the generated fixtures for each batch. Offline verification covered both complete batches.

```bash
cargo fetch --locked
python3 research/cart_return/study.py .runs/return-live --live --archive .runs/return-live.zip
```
