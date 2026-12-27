# One opening timer for three piston signals

The [24×9×7 build](../discoveries/three-shared/README.md) uses one lever for both directions. The earlier [24×9×13 design](RELEASE.md) needed four subtraction comparators and 119 repeaters. Sharing the opening timer reduced that to two comparators and 60 repeaters. Bounding volume fell from 2,808 to **1,512**, a 46% reduction. The open snapshot includes 72 hallway blocks outside the door plane. Even the 7×9×1 mechanism alone exceeds the provisional [entityless target](THREE_RECORDS.md) of 55.

## Why the second observer pulse is harmless

The [earlier timing search](../research/passive/release_search.json) found a working setting with equal widths for the long upper pulse and the floor pulse. This lets the two share a source. One comparator generates a 22-game-tick pulse on release. A repeater under the observer feeds the floor. A longer delay feeds the upper piston bank. The observer generates the short upper pulse from the leading edge.

The observer also responds to the falling edge. Its second output reaches the upper line while the longer signal already holds it high. The door therefore sees only the two intended pulses. During closing, a separate comparator and an observer underneath it supply the early upper and middle signals.

The following times are game ticks within each transition, with the lever operated on tick 1. Coordinates refer to the [stone schematic](../discoveries/three-shared/open.litematic). Each plus marks a rising edge and each minus a falling edge.

| Component | Position | Closing | Opening |
|---|---|---|---|
| Shared timer output | 12,7,6 | None | +44 −66 |
| Observer at split | 10,7,6 | None | +46 −48 +68 −70 |
| Upper bank | 7,7,3 | +10 −14 +28 | −28 +52 −56 +62 −84 |
| Middle | 7,5,3 | +16 −18 | None |
| Lower bank | 2,1,4 | +28 | −28 +50 −72 |
| Floor observer | 6,1,3 | +46 −48 | +46 −48 +68 −70 +90 −92 |

## Verification

The [Java 26.3 report](../research/passive/shared.json) covers two origins, stone and quartz panels, one orientation and three uninterrupted cycles per case. The simulator and Java agreed on all 1,825,464 ordered events and every sampled piston power state. Both traces passed the open and closed grid checks. Java reported a clear path at open deadlines and a blocked path at closed deadlines. All 72 hallway cells remained unchanged, with zero sampled entities and no static setup issues.

| Input | Cycles | Ordered events | Last close write | Last open write |
|---|---:|---:|---:|---:|
| Lever on east face | 12 | 608,160 | 62 | 106 |
| Same lever with unrelated switch nearby | 12 | 608,760 | 62 | 106 |
| Repeater replacing the lever | 12 | 608,544 | 64 | 108 |

The disturbance cases added an isolated lever at (0,4,1) and toggled it on closing tick 88 and opening tick 112. None of the 24 toggles produced another block write through the end of that wait. The repeater cases replaced the east-facing lever at (23,7,3) with a one-tick repeater powered from (24,7,3). This exercises the original attachment face. The external source added one column to the fixture and two game ticks to every checked signal.

The server installed exact block states with updates suppressed and scripted the interactions. Survival construction, human interaction, restart reliability, oblique visibility and orientation coverage remain unverified. The full project box includes all wiring and supports. No community volume exclusions have been applied.

## A simpler pulse in simulation

The [delay sweep](../research/passive/shared_search.json) varied four repeaters from one to four redstone ticks each. Rows list the short upper delay, floor delay, then the two serial delays of the long upper branch. Of 256 assignments, 32 met all six deadlines. Another 220 missed the first opening at game tick 216 and four moved blocks outside the fixture at tick 178. All 32 successes used equal short and floor delays. The exported setting is (2, 2, 4, 4).

When both upper pulses rise together, the short branch may be redundant. [Removing it](../research/passive/omit_short.json) saved an observer, a repeater and six wire or support blocks without changing the bounding box. Nine of 64 assignments passed. The remaining 55 failed the first opening. Every passing pair of upper delays summed to one redstone tick more than the floor delay. The first column is null for the omitted branch. This result covers only the simulated stone fixture at the first site. The exported design and Java evidence still include the short branch.

## Reproduction

After building the release examples and binaries, run the following from the repository root. A STOP file beside the search output interrupts between batches. For a new server capture, replace the replay option and filename with `--archive` and a new path.

```sh
set -e
out=$(mktemp -d)
python3 -B research/passive/release_search.py "$out/shared_search.json" --shared
python3 -B research/passive/release_search.py "$out/omit_short.json" --omit-short
cmp "$out/shared_search.json" research/passive/shared_search.json
cmp "$out/omit_short.json" research/passive/omit_short.json
python3 -B research/passive/verify.py "$out/replay" --mode shared --replay evidence/exchange-shared.zip
cmp "$out/replay/report.json" research/passive/shared.json
python3 -B research/passive/export_release.py "$out/export" --shared
cmp "$out/export/layers.json" discoveries/three-shared/layers.json
```
