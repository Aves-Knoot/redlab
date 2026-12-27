# Center double extraction from one upper switch

**The upper assembly now clears (2,4) and parks all three top stones.** Moving the rear piston one column east from the [three-switch experiment](COUPLED.md) places the traveling front beside the signal path. A single physical switch H at (5,6) runs this subsystem in Tickwright. The driver makes **11 clicks to open and 3 to close**. A single click failed. The bottom row and (1,4) remain blocked at the open deadline. This is a partial mechanism in a 6×9×1 box, with 38 occupied cells when closed, including heads.

[Fixture generator](../research/reach/reach.py) · [Simulation measurements](../research/reach/report.json) · [Trace checks](../research/reach/test_reach.py)

## Two signal paths

H starts on, attached to the underside of a powered note block. Dust above the note block feeds a westward comparator and a four-redstone-tick repeater. These drive the rear sticky piston at (2,8). Two observers immediately west of the note block produce a separate, faster signal for the downward-facing front. An observer at (1,8) watches the rear base and drives stone and dust at the left edge. This retains the single-piston stroke in column one.

The first three clicks let the front push the center column down one block. A regular piston at (2,1) returns the column. The default correction uses a sculk sensor at (4,1) and a westward repeater at (3,1) on stone. The first correction begins at tick 7. The space at (2,2) must remain available during the downward stroke. With the sensor removed, the simulator left a stone there and failed to fill (3,6).

In the default trace a stone reaches (2,6) at tick 33, then (3,6) at tick 36. The rear extends at tick 35. The lowered front extends at ticks 40, 45 and 49. The center aperture cell empties at tick 50 and a stone settles at (2,5) at tick 52. The final transfer fills (3,6) at tick 60 and (2,6) at tick 62. All three frame positions in row six are occupied at the deadline.

## Timing and limits

The opening clicks occur at ticks 1, 2, 3, 26, 33, 37, 40, 41, 45, 55 and 56. The closing clicks occur at 176, 177 and 182. The test checks all cells at ticks 175 and 301, then repeats twice without rebuilding. The short opening sequence came from varying pulse intervals around a center-column transfer, then adding the initial column correction. A one-click opening and a separate one-click closing control missed their targets.

All 16 combinations of sensor type (ordinary or calibrated with no calibration input), sensor X (4 or 5) and correction repeater setting (1 through 4) passed three cycles in planar_drive. Moving the sensor to X=5 adds dust at (4,1) and its support. The control_trace runner also reproduced all six default grids from eight setup ticks. **One setup tick failed the first opening.** The rear piston began retracting at tick 7 instead of 12. The expected stone at (3,6) remained at (2,4). The next five endpoints matched. Both runners use the same simulation engine.

These are raw states with a powered comparator, one origin and one orientation. The tests do not establish vanilla behavior, construction, immunity to other vibrations or operation with a working lower stack. The [disturbance result](FORKED.md) makes unintended sensor triggers a particular concern. A complete layout still needs a second extractor for column one and automatic timing.

## Reproduction

Use a fresh output directory. The script submits 16 three-cycle variants and three negative controls serially. The tests add two fixed initialization traces.

```sh
cargo build --release --locked -j 1 --example planar_drive --example control_trace
python3 -B research/reach/reach.py .runs/reach
python3 -B -m unittest discover -s research/reach
```

## Independent Java replay

The [server test](../research/passive/extract.py) forces the same two starting waits in Java 26.3 and the simulator. At each of two origins the eight-tick setup passed all six partial endpoints. With a one-tick setup the first opening left stone at (2,4) and air at (3,6) in both locations. Every later endpoint matched. The initial block grids were identical. Both engines agreed on all 83,258 ordered events and all piston power masks. The setup sensitivity remains a failure. The lower correction hardware also occupies space needed to operate the earlier lower assembly.

[Replay archive](../evidence/exchange-extract.zip) · [Discrepancies by trial](../research/passive/extract.json)

```sh
python3 -B research/passive/verify.py .runs/replay-extract --mode extract --replay evidence/exchange-extract.zip
cmp .runs/replay-extract/report.json research/passive/extract.json
```
