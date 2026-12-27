# A narrower relay for the two-lever 3×3 door

The [earlier roof connection](INTERLOCK.md) fit in 9×9×1. Moving the relay beside the left pistons saves a column. The 8×9×1 rig uses 72 cells of bounding volume, including the two controls. It still needs **nine scripted clicks to open and seven to close**. The [community input rule](THREE_RECORDS.md) requires a single interaction per transition.

## Signal paths

The [mechanism](../research/passive/riser8.py) starts open with both levers off. Coordinates are relative to the minimum corner. The aperture covers X = 3–5 and Y = 3–5 at Z = 0.

- A at (3,1) powers a dropper. A repeater relays the change to a second dropper at (0,1). Four observers in the left column carry a pulse up to a copper bulb. A comparator feeds the roof dust and an observer watches the comparator for the left pistons.
- The bottom row watches the repeater. Every A click changed the comparator after 11 game ticks and raised the right floor output after 17. The floor pulse lasted two ticks.
- F at (7,5) operates the side bank and upper corner. A two-tick pulse takes two lever uses. The second schedule below uses uniform pulse widths so that a future circuit can generate them.

| Schedule | A opening | F opening | A closing | F closing |
|---|---|---|---|---|
| Original | 1, 33, 74 | 3, 5, 36, 39, 82, 89 | 7 | 1, 2, 4, 6, 11, 12 |
| Shorter | 1, 21, 37 | 3, 5, 25, 27, 47, 49 | 8 | 1, 3, 5, 7, 11, 13 |

Tick 1 starts each transition. The first closing window lasts 40 ticks, so opening tick 1 is absolute tick 41. Opening lasts 96 ticks in the original test and 72 in the shorter test. The second timing variant adds 24 ticks to each window. In the first trial of each schedule the passage became walkable on opening ticks 89 and 52 respectively. The last writes were at opening ticks 93 and 56. These are internal measurements with scripted input.

## What can be shared

The [simulator search](../research/passive/riser8_search.py) checks exact endpoints over three cycles. The [results](../research/passive/riser8_search.json) separate motion beyond the box from ordinary mismatches.

| Test | Trials | Passed | Mismatch | Outside box |
|---|---:|---:|---:|---:|
| Start open or closed | 2 | 1 | 1 | 0 |
| Opening with equally spaced side pulses | 2,014 | 20 | 1,906 | 88 |
| Closing with independently varied gaps | 4,599 | 62 | 4,097 | 440 |
| Same side pulses for both transitions | 106 | 0 | 102 | 4 |

The successful opening spacings were 22–26 ticks. Every successful closing started with a four-tick gap. The shared test held A's opening ticks fixed, varied its single closing click and tried F pulses at 3, 25, 47 or 3, 25, 29, 47. Neither pattern worked in both directions. This leaves other timings and mechanisms open. A useful next test is to derive the early second closing pulse from a local state change.

In the closed initialization control the downward piston at (6,6) started moving during simulator setup. This happened before any input. Starting open avoided that issue. A fresh placement of specified block states and a saved-world restart are separate tests.

## Vanilla Java 26.3

Both schedules ran at two locations with two wait lengths and three cycles per case. The [original](../research/passive/riser8.json) and [shorter](../research/passive/riser8fast.json) trials matched the simulator on 122,712 and 122,520 ordered events respectively and on every sampled piston power. Each trace independently passed the lever, timing, aperture, frame, exact state and bounds checks. Java reported a clear passage when open and a blocked passage when closed at each settled deadline, with zero detected entities. The 24 cycles cover the bare mechanism. The surrounding hallway, angled views, survival construction, reloads, player and repeater operation remain untested here.

With the release examples built, run the following from the repository root. A STOP file in the output directory interrupts the search between batches. Replace the replay argument and its filename with `--archive` and a fresh archive path for a new local server run.

```sh
set -e
out=$(mktemp -d)
python3 -B research/passive/riser8_search.py "$out/search.json"
cmp "$out/search.json" research/passive/riser8_search.json
for mode in riser8 riser8fast
do
    python3 -B research/passive/verify.py "$out/$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
    cmp "$out/$mode/report.json" "research/passive/$mode.json"
done
```
