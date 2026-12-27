# A single-layer two-cart relay

**Two temporary straight rails center both carts while preserving the offset toward the gold plate.** In Java 26.3 the operating core fits **3×4×1** with seven permanent blocks and two minecarts. The working version with the lever underneath fits **3×5×1**. All 24 trials of this version using powered rail guides with no current completed five cycles apiece, with both measured cart hitboxes inside the layer throughout operation.

The [earlier design](PLATE.md) used two curved rails to shift the carts inward. It also left them overhanging the side. The new procedure adds a straight guide under each cart and a connecting rail between them after the curves are gone. Each guide changes the transverse coordinate from 0.75 to 0.5. The longitudinal coordinates stay at 0.75 and 2.25. Every guide is removed before use.

## What fits in a single layer

Dimensions are along the piston row, vertically, then across the row. They include swept block cells and measured cart bounds, excluding temporary scaffolding. Placed counts omit the two generated piston heads.

| Operating configuration | Placed blocks | Swept dimensions | Java result |
|---|---:|---|---|
| Core alone, before counting input | 7 | 3×4×1 | Core measured in powered trials |
| Core with lever underneath | 8 | 3×5×1 | 24/24 with powered rail guides, 8/8 with ordinary rail guides |
| Core with lever on south face | 8 | 3×4×2 | 24/24 plus 8/8 with reversed cart placement order |
| South lever and two dust on their supports | 12 | 3×4×3 | 8/8, far dust received only the second step |

The plate itself is the output of the one-layer version. **The loaded readout extends outside the layer.** No in-plane downstream circuit, reload, integrated door, independent replication, survival construction or record is established here. Temporary rails, their supports and the carts before centering need room in the next layer during construction.

## Build and operate

Use the unrotated fixture `layer_bottom_0_23@r0` in the [evidence archive](../research/plate/layer.zip). Coordinates are x east, y up and z south. The operating core lies at z = 0, y = 1 through 4. The initial bed consists of three stone blocks at y = 0 spanning x = 0 through 2.

1. Build the [two cart elevators](PLATE.md#construction) on that bed. Set upward sticky pistons at (0,1,0) and (2,1,0) with stone in between. Give each piston a stone payload and place glass between the payloads. Install the five temporary rails in the original order, place a minecart item on each bend, then break the five rails and their two southern supports. Keep the foundation for now.
2. At y = 3 and z = 0, place powered rails with no current on the central glass, the west stone, then the east stone. Use the exposed north-west and north-east corners of the stones to reach past the stationary carts. The [fixture](../research/plate/layer.py) uses ticks 24 to 26. Both cart centers are aligned by the end of tick 26. Break the west, east and central guides in that order at ticks 30 to 32. Remove the three bed stones.
3. Attach the lever at (1,0,0) on the underside of the central stone at (1,1,0). Switch it on to raise both carts. Place a light weighted pressure plate at (1,3,0) on the glass. In the alternate configuration the lever sits at (1,1,1), outside the plane. The optional readout places stone supports at (1,2,1) and (1,2,2) with dust on top of each.
4. Release the lever once at T. Both elevators lower. The first detected contact gives strength **1 at T + 7**. The next scheduled check gives **2 at T + 17**. Reactivate the lever once to lift the carts. With 23 ticks between clicks, power returns to **0 at T + 27**. Repeat after another 23 ticks. At 17 ticks between clicks, the recheck still precedes piston movement and the zero occurs at +27. At 37 ticks the zero occurs at +47.

The Java harness uses synthetic creative item placement and scripted block removal without drops. Access and timing are idealized. All cart creation is by minecart items. The first operating release is tick 57. Only ten lever uses occur in the five operating cycles.

## Measurements and failure controls

The observation driver adds the six coordinates from the game's entity bounding box to every cart sample. The checker tests horizontal stability, matching center and bounds, constant dimensions and layer containment from tick 36 onward. It computes the swept dimensions from block occupancy during use and sampled cart boxes. It also requires the original signal, identity, exact cart position and velocity at the endpoints, event timing, and full raised-grid reset of the [plate tests](PLATE.md#controls-and-evidence).

* Both centered hitboxes span about **0.0100 to 0.9900** across the layer. Width is 0.9800000191 blocks. The full observed vertical span during use is y = 3 to about 4.71. Bounds are sampled at tick ends, so sub-tick motion is outside the measurement.
* Omitting one or both outer guides still delivered the expected power sequence in all 16 controls. At least one body reached about 1.24 across the layer, so every control failed containment. At 15 ticks between clicks, all eight centered trials stayed inside but lost the second power level.
* The single JVM recorded 96 fixtures at four headings and two origins, (4,100,4) and (14,110,14). It collected 28,096 ticks, 278,728 entries and 53,600 cart samples. The checker assessed 49,472 hitboxes from tick 36 onward. Across all fixtures 88 delivered the signal, 80 stayed in the layer and 72 did both. Of those 72, **32 also fitted the entire tested input and output arrangement in one layer**.
* Tickwright rejected the initial curved rail construction in all 96 full placement attempts after substituting cart creation. The second prediction starts from the offset cart positions as in the earlier experiment, retaining the new straight rail actions. From tick 24 onward 92/96 pairs matched exactly on ordered block activity and cart motion. Four ordinary-rail cases first disagreed on the middle guide's orientation at tick 24. Java wrote east-west and Tickwright wrote north-south. All 24 bottom-lever trials with powered rail guides matched. Hitboxes are measured independently in Java and excluded from the simulator equality check. All unsupported and divergent cases remain in the archive.

## Replay

Use Python 3.12+ and new directories at repository root. The first three commands are offline. The last two use the locked [cart runner](../research/cart/sim.rs) and [project toolchain](../THIRD_PARTY.md) respectively. The live capture uses one Java process at a time, one active CPU, a 1,400 MiB heap and an eight-minute server timeout.

```bash
python3 research/plate/test_plate.py
python3 research/plate/test_layer.py
python3 research/plate/layer.py .runs/layer-check --replay research/plate/layer.zip
python3 research/plate/layer.py .runs/layer-sim --replay research/plate/layer.zip --simulate
python3 research/plate/layer.py .runs/layer-live --live --archive .runs/layer-live.zip
```
