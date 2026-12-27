# One click per transition in the 54-cell mechanism

The [community rules](THREE_RECORDS.md) require one action to open and one to close. A single lever can generate many internal pulses. Asking the player to supply extra pulses disqualifies a design. This study measures partial movement, exact return of the grid and timing separately. No case reached a full opening.

## Moving six panels leaves four out of place on return

The [first screen](COUPLED.md) kept the wiring fixed around the switches. The [new search](../research/passive/settled.py) keeps only lever K and varies 17 positions, including the upper repeaters, observers, vibration detectors and wool. Seed 931 generated 50 rounds of 192 distinct configurations. The archive keeps one representative per set of empty passage cells and activity class. It favors correct frame cells, then fewer wrong positions in the full grid, then fewer edits. New trials mix fresh samples, mutations and exchanges of the lower circuitry between archive entries. Concurrent workers preserve evaluation order.

In Tickwright the lever starts on. After eight settling ticks, a click starts a 120-game-tick wait. A quiet result has no pending block ticks, moving pistons or active sensors at that instant. A vibration could still be in flight. The full comparison also checks the surrounding frame and all machinery. A separate replay permits the second click even when the opening failed.

| Empty passage cells | Quiet at tick 120 | Busy at tick 120 | Quiet cases checked for return | Exact returns in that check |
|---|---:|---:|---:|---:|
| 0–2 | 1,965 | 2,337 | — | — |
| 3 | 1,119 | 1,533 | 1,119 | 0 |
| 4 | 697 | 880 | 697 | 0 |
| 5 | 262 | 263 | 262 | 0 |
| 6 | 39 | 41 | 39 | 0 |

The [report](../research/passive/settled.json) also records 447 setup mismatches and 17 cases leaving the box. Of the 2,117 extra return checks, 56 left the box and 2,061 missed reset. Separately, of 180 archive representatives tested for reset, two returned exactly. They cleared only one or two cells. A second run with two workers reproduced the three-worker archive.

[Java 26.3 trials](../evidence/exchange-returning.zip) used two origins, one settling tick and waits of 120 and 240 ticks. All 113,668 ordered events and power masks agreed with the simulator. The [per-trial checks](../research/passive/returning.json) include native passage collision.

| Archive index | Clear after first click | Clear after second | What happened |
|---|---:|---:|---|
| 0 | 6 | 4 | Both former upper levers became calibrated sensors. Stone replaced the western repeater. The last write was at tick 32 after each action. |
| 47 | 2 | 0 | With the upper switches removed, only the bottom corners moved out of the passage. The initial grid returned exactly. |
| 71 | 6 | 7 | Motion continued at both deadlines. The extra clearance happened during the attempt to close. |

Case 0 at the two deadlines, viewed along Z. Hashes are stone, dots are empty and the top row is Y=5.

```text
After opening    After closing
...              ...
##.              ##.
.#.              ###
```

## Moving the input to the side

Lever H at (5,6) now starts on. Two right-hand door pistons and the upper storage piston start extended. Switching off pulls two right-hand stones. The [upper route](UPPER.md) moves another stone at (2,5). A redstone block at (4,1) holds the lower storage piston extended.

The [side search](../research/passive/bridge.py) tries four choices at (5,0), seven at (5,1), six at (5,2) and four western repeater delays. Of 672 layouts, 624 were quiet at tick 120. For all 232 quiet layouts clearing four or more cells, the second test required the complete starting grid at each of three returns. Two [configurations](../research/passive/bridge.json) passed. Both used the shortest repeater setting and a downward-facing observer above a sculk sensor. The observer powers wool directly under the lowest right-hand piston. One uses an ordinary sensor, the other a calibrated one without a filter signal.

### What the wool changes

[Java capture](../evidence/exchange-wool.zip) · [Fixture generator](../research/passive/wool.py) · [Measurements](../research/passive/wool.json)

The four variants used the same click times of 1, 121, 241 and 361 at each of two positions. Each action had 120 game ticks to settle. The server and Tickwright agreed on all 45,368 events and the per-tick piston power masks. The results were identical at both origins in both cycles.

| Detector and bridge | Clear on opening | Last write relative to action | Exact grid on return |
|---|---:|---:|---|
| No sensor, wool | 3 | 10 | Yes |
| Ordinary sensor, wool | 4 | 59 | Yes |
| Calibrated sensor, wool | 4 | 39 | Yes |
| Calibrated sensor, stone | 3 at deadline | Still running | No |

The calibrated sensor changes at ticks 13, 23 and 33 on the first opening. Each change triggers the observer two game ticks later. This gives the piston three pulses. With wool at (5,2), the sensor receives no further signal before the next click. Stone conducts the pulses too, but the sensor keeps activating. The difference is consistent with wool blocking the return vibration path. The traces do not identify the source of each vibration.

The repeatable partial opening clears the right column and the top middle cell. Five passage cells remain blocked and only seven of the twelve frame positions have stone. All runs used one orientation, raw initial block states and actual lever use. No full passage, external repeater operation, survival construction, player disturbance tolerance or persistence has been established. Next, try coupling a second shielded detector to a lower piston while maintaining those four clear cells and a complete return.

## Reproduce

Use the [pinned dependencies](../THIRD_PARTY.md) and unused output paths. Place STOP in a search directory to halt between batches. Replace --replay with --archive and an unused destination for fresh server traces.

```sh
set -e
cargo build --release --locked --example planar_drive --example control_trace
python3 -B research/passive/settled.py .runs/settled --workers 2
cmp .runs/settled/settled.json research/passive/settled.json
python3 -B research/passive/bridge.py .runs/bridge
cmp .runs/bridge/bridge.json research/passive/bridge.json
for mode in returning wool
do
  python3 -B research/passive/verify.py ".runs/replay-$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
  cmp ".runs/replay-$mode/report.json" "research/passive/$mode.json"
done
python3 -B -m unittest discover -s research/passive
```
