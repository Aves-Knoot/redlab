# Eight panels from one timed lever in 54 cells

**One lever and a vibration sensor move eight of nine panels in a 6×9×1 box.** The shorter script uses ten clicks to move the panels and six to reset. One click alone moves at most six in these tests. The left middle stone remains in the passage, and an unrelated lever can activate four panels. These failures prevent a [record comparison](THREE_RECORDS.md).

[Generator and grader](../research/passive/pitch.py) · [Simulator sweep](../research/passive/pitch_search.py) · [Sweep results](../research/passive/pitch_search.json) · [Java traces](../evidence/exchange-pitch.zip) · [Scores](../research/passive/pitch.json) · [Control traces](../evidence/exchange-pitchcontrol.zip) · [Control scores](../research/passive/pitchcontrol.json)

## Mechanism

The [two-lever sensor design](LISTEN.md) had a second upper piston stage and two horizontal pistons to store the extra panel. In this experiment a single lower switch drives the [lower double extender](COUPLED.md) and the lowest right panel. The upper double and its storage pistons have been removed. A sensor in the upper right sends pulses down and left through two observers. The remaining upper mechanism cannot pick up the stone at (1,4).

View along Z, with X increasing eastward. The lever L stays on at both deadlines. Lowercase letters give the directions of sticky pistons. W is an extended base and * its head. O marks an observer, S the sensor, G glass, X obsidian, B white wool, # stone, + dust, N a note block and t a wall torch.

```text
Y   Closed   Partial
8   G+++OS   G+++OS
7   GddBGO   GddBGO
6   B...#B   B##.#B
5   ####.w   #...#w
4   ####.w   ##..#w
3   ####.w   #...#w
2   X..*WO   X###wO
1   +uut#N   +uut#N
0   #OuOL.   #OuOL.
    012345   012345
```

For the first short opening, the ordinary sensor activated at game tick 15, entered cooldown at 45 and returned to idle at 55. Both observers pulsed at 17, 47 and 57. Those same ticks extended the two ceiling pistons and the two highest right pistons. With the calibrated sensor the corresponding pulses came at 12, 22 and 32. The calibration face points north with no input. The faster response does not isolate this sensor from other nearby activity.

## What was measured

The simulator screened 1,024 combinations of sensor, roof wiring, wool, storage block and lower detector. Of these, 960 missed the partial target and 32 more failed reset. All 32 remaining layouts also passed three simulated cycles with shorter waits. All had wool at (3,7) and (5,6) with glass at (4,7). The screen used fixed click times. It does not establish that those materials are required with other schedules.

The server tested two of these layouts with 120 and 156 game ticks per transition at each of two positions. Each trial ran three cycles from a preset grid. The shorter program uses the [lower click times](../research/passive/coupled.py). The repeated program uses [the same 18 clicks](../research/passive/swap.py) in each direction.

| Sensor and program | Clicks per cycle | Last opening write | Last closing write | Partial cycles |
|---|---:|---:|---:|---:|
| Ordinary, short | 16 | 61 | 67 | 12 |
| Calibrated, short | 16 | 36 | 36 | 12 |
| Ordinary, repeated | 36 | 68 | 58 | 12 |

Times count from the first input in each direction as tick one. Every partial checkpoint had eight passage cells clear and eleven stone frame positions. Position (3,6) was empty. Each closure returned to the complete initial grid. The native collision test never found a clear passage. Java 26.3 and Tickwright agreed on all 697,488 ordered events and sampled piston power masks.

## One action and interference

Twelve additional Java trials tested two positions and both sensor types. A single click on the operating lever at (4,0,0) cleared just the two lower corners with the ordinary sensor. The calibrated sensor also cleared the top row and middle right panel. The second click at tick 121 restored the initial grid in all four cases.

In a separate test the operating lever stayed on. A test lever at (5,8,3) cleared the two leftmost ceiling panels and the two highest right panels. One white wool block at (5,8,1) stopped that response for both sensors. The disturbance fixtures measure 6×9×5 including the external lever and support. The added shield would extend outside the original box. No protection against other directions or player movement has been established. The control traces agreed on all 70,580 ordered events and piston power samples.

The next mechanical test needs a way to reach (1,4) and put its stone at (3,6) without losing the signal across the ceiling. The [one-click perimeter circuit](PERIMETER.md) has different geometry and leaves a different panel behind. Its one-action result does not transfer to this rig.

## Reproduction

Build the release examples. The screening script checks for STOP in its output directory between batches. For fresh Java captures, use the [server setup](CONTROLS.md), a new directory and the archive option in place of replay.

```sh
python3 -B research/passive/pitch_search.py .runs/pitch-screen
cmp .runs/pitch-screen/report.json research/passive/pitch_search.json
for mode in pitch pitchcontrol; do
    python3 -B research/passive/verify.py ".runs/replay-$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
done
```
