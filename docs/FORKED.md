# Seven reversible panels from one input

**Two cells remain blocked.** This experiment uses one action to open part of the 3×3 and one to restore the starting grid. The same partial movement works when a repeater drives the input block. It advances the wiring problem but loses the two rear pistons from the [complete scripted mechanism](COUPLED.md). Getting from seven cells to nine will require different mechanics or routing.

[Build and verification code](../research/passive/forked.py) · [Java measurements](../research/passive/forked.json) · [Replay archive](../evidence/exchange-forked.zip)

## What moved

The drawings show only the nine passage cells. Each hash is stone. Each dot is air. X increases to the right.

```text
Closed      Lower change      Both changes
###         #..               ...
###         ##.               ##.
###         ...               ...
```

The three right-hand cells and the top middle cell were already working in the [four-panel rig](ONE_CLICK.md). The new lower circuit pulls the two remaining bottom stones. The upper circuit adds the top left stone. This leaves ten of the twelve frame positions filled with stone on the seven-panel version. A full opening still needs storage for the two stones at (1,4) and (2,4).

### Reusing the sensor

The calibrated sensor at (5,0) already operates the bottom right piston. Its state changes now also trigger observers at (4,0) and (3,0) looking east. They pulse a note block at (2,0) directly under the middle bottom piston. An observer at (1,0) watches that note block, powers stone at (0,0) and relays the signal into dust at (0,1). Wool at (3,1) and (5,2) limits feedback. There is no calibration signal.

In the first internal-lever trial the sensor changed at ticks 13, 23 and 33. For each change the right piston extended two ticks later, the middle four ticks later and the left six ticks later. Each of those pistons extended three times during one action. The full lower circuit finished its writes by tick 43.

### Reusing the upper pulse

A waxed copper bulb at (2,8) receives the signal from the two repeaters. Its pulse drives the top middle piston. An observer at (1,8) watches the bulb and powers the stone at (0,8), then dust at (0,7) on obsidian. The top middle piston extended at tick 6 and the top left at tick 8 in the internal-lever trial. The bulb stays lit after one action and returns to its original state after the next.

## Input checks

Both mechanisms were tested at two origins using Java 26.3. Each fixture ran two continuous cycles. Lever uses were 120 game ticks apart. The remote rig powered the same note block through the same face as the wall lever. The repeater changed at ticks 2, 122, 242 and 362. These times use the test harness clock.

| Input | Full test box | Last write after each action, counting the action tick | Cycles per mechanism |
|---|---|---:|---:|
| Internal lever at (5,6) | 6×9×1 | 43 | 4 |
| Lever on the outside of a note block at (5,6) | 6×9×2 | 43 | 4 |
| Repeater driving the note block, test lever behind it | 6×9×3 | 36 | 4 |

The mechanism occupies a 6×9×1 layer. The test boxes include all input hardware. The different last-write times show that the input method affects timing even when the endpoint grids agree. These values do not measure full opening latency.

All 24 partial cycles restored the starting grid and were idle at both deadlines. The server and simulator matched all 121,188 ordered events and piston power masks. No trial cleared the full passage. Tests used raw starting states and one orientation. They do not establish lawful construction, long-term reliability, visibility, reload behavior or competition size.

## Limits of the wiring search

The [simulation sweep](../research/passive/fork_search.py) checks the first opening after 120 ticks. A quiet snapshot means no scheduled block ticks and no visible moving piston or active sensor. The [recorded return tests](../research/passive/fork_search.json) then compare the entire starting grid after each of three cycles. Those tests do not require identical intermediate openings. The separate server trials above check the partial openings on both cycles.

| Changes | Layouts | Quiet at the first deadline | Sent to return test | Returned three times |
|---|---:|---:|---:|---:|
| Lower circuit with two sensor types and six receiver blocks | 12 | 12 | 12 clearing at least five | 12 |
| Both circuits with two sensor types, four upper receivers, two support choices and sixteen delay pairs | 256 | 256 | 96 clearing seven | 4 |
| Restore both rear pistons and vary five lower sites | 4,224 | 1,774 | 2 clearing five | 0 |

Five lower variants cleared six. The four upper passes used a waxed bulb with both repeaters at one redstone tick. The Java tests used obsidian under the upper dust. The restoration test also began with the westward lower storage piston retracted, while keeping a stone in its target frame cell for the opening check. In that group 64 setups mismatched and 2,386 were still active at the opening deadline. The specific substitutions tested do not demonstrate a general lower bound.

### Can timing alone clear the remaining stones?

In the [serialized model](../research/passive/fork_motion.py), both missing rear bases have been replaced by circuit components. Every remaining piston can be actuated independently. Each legal move is a completed extension, retraction or short pulse that leaves its load behind. Panel and frame stones may move. The circuit and other supports are fixed obstacles. Explore all reachable grids in the six-by-nine plane and deduplicate by the entire grid.

The [enumeration](../research/passive/fork_motion.json) exhausted 15,552 states and 173,664 legal transitions. Sixteen states had seven empty cells. Neither (1,4) nor (2,4) ever emptied. At most ten frame positions held stone. This applies only to this particular seven-panel layout and the stated transition rules. Overlapping, interrupted and simultaneous motion in Minecraft can differ. The earlier [three-lever mechanism](COUPLED.md) reaches both positions with different hardware.

## Unintended activation

[Disturbance test](../research/passive/disturb.py) · [Observations](../research/passive/disturb.json) · [Replay](../evidence/exchange-disturb.zip)

The door lever remained untouched. A second lever at (5,0,3) mounted on stone at (5,0,4) was switched at ticks 1 and 121. There is no electrical connection between the two mechanisms. At both origins, with air or stone at (5,0,1), the calibrated sensor activated at ticks 3 and 123. The entire bottom row opened after the first unrelated click and returned after the second. Each trial recorded 213 writes inside the door layer. With white wool at (5,0,1), the same switch caused no sensor activation and no writes in the door. Java and Tickwright agreed on all 15,296 ordered events and power masks.

This identifies a reliability failure even before testing walkers or mobs. The extra wool is outside the single layer. It blocks the tested path only. A controller that depends on shielding has to include the shield in its design and measurement. Further searches should retain a route to both middle stones and test off-target inputs before promoting detector-based wiring.

## Reproduce

Use [pinned tools](../THIRD_PARTY.md) and fresh output paths. Both searches check for a STOP file in their output directory. For a new server capture, use --archive with a fresh destination in place of --replay.

```sh
set -e
cargo build --release --locked --example planar_drive --example control_trace
for name in fork_search fork_motion
do
  python3 -B "research/passive/$name.py" ".runs/$name"
  cmp ".runs/$name/$name.json" "research/passive/$name.json"
done
for mode in forked disturb
do
  python3 -B research/passive/verify.py ".runs/replay-$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
  cmp ".runs/replay-$mode/report.json" "research/passive/$mode.json"
done
python3 -B -m unittest discover -s research/passive
```
