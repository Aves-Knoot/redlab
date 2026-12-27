# One lever in three layers

The [22×9×3 design](../discoveries/three-thin/README.md) operates the full 3×3 with one lever. Its 594-cell box is **61% smaller** than the [previous 24×9×7 design](SHARED.md). Repeater count dropped from 60 to 36. The controller and the seven-wide piston assembly still exceed the [provisional size targets](THREE_RECORDS.md).

## Shared wiring

The lever powers the middle of three parallel lines. Two taps on that line arrive at different times, both at strength 15. They feed the side inputs of two subtraction comparators. Previously each comparator needed a separate line to delay its side input.

* **Closing.** At the first comparator the rear input rises two redstone ticks before the side input. The resulting short pulse starts the upper bank, and an observer beneath that comparator triggers the middle bank. The steady line holds the upper and lower mechanisms closed.
* **Opening.** At the other comparator the side input falls eleven redstone ticks before the rear input. A common chain of three four-tick repeaters delays the pulse. At the split the floor branch waits three redstone ticks and the upper branch waits four. This supplies a single upper pulse on release. The earlier version sent two.
* **Floor.** The two lower lines approach from opposite sides and power solid blocks beside a dust cross. One carries steady power. The other carries the opening pulse. The cross controls the piston and neighboring dropper that start the floor sequence.

The following coordinates use the three-layer export. Add two to Z for the extended hallway fixture. Times are game ticks from the lever action on tick one. Plus marks a rising edge and minus a falling edge.

| Component | X, Y, Z | Close | Open |
|---|---|---|---|
| First comparator | 18, 7, 0 | +4 −8 | None |
| Second comparator | 15, 7, 2 | None | +12 −34 |
| Upper bank | 7, 7, 1 | +8 −12 +22 | −22 +46 −68 |
| Middle | 7, 5, 1 | +14 −16 | None |
| Floor steady line | 3, 1, 0 | +22 | −22 |
| Floor pulse line | 3, 1, 2 | None | +44 −66 |
| Floor observer | 6, 1, 1 | +40 −42 | +40 −42 +62 −64 +84 −86 |

## Timing search

The [bounded sweep](../research/passive/thin_search.json) varied the floor and upper branches from 1 to 4 redstone ticks each, the common opening delay from 9 to 12 and the middle delay before the final repeater from 3 to 5. Of 192 assignments, 64 missed the first closed grid and 126 missed the first reopening. Two passed all three simulated cycles. Both used (3, 4, 12) for the opening path, with either 3 or 4 for the middle. The exported version uses 3. Starting the compact simulator from the powered snapshot also passed three cycles. That check does not save and reload a world.

## What the tests measure

The open-state [fixture generator](../research/passive/thin.py) specifies stone or quartz panels, two positions and one orientation. The extended test adds 48 hallway blocks outside the three-layer box. Its direct and disturbance fixtures span 22×9×7. The repeater fixture spans 23×9×7 because an external lever drives the repeater from X = 22. For the compact tests the only blocks removed are the two outer rings on each end of the hallway. The three-layer export includes all the wiring, both inner rings and the lever.

The standard schedule allows 96 game ticks after closing starts and 120 after opening starts. Some combinations add 24 ticks to both intervals. The rapid schedule switches after 42 and 90 ticks. The input click counts as the first game tick. Last-write times include internal movement after the passage changes state.

[Extended report](../research/passive/thin.json) · [Extended Java traces](../evidence/exchange-thin.zip) · [Compact report](../research/passive/thin_core.json) · [Compact Java traces](../evidence/exchange-thin_core.zip)

| Configuration | Cycles | Ordered events | Last close / open write |
|---|---:|---:|---:|
| Extended, direct lever | 12 | 409,452 | 42 / 90 |
| Extended, separate disturbance lever | 12 | 410,052 | 42 / 90 |
| Extended, repeater on the same input face | 12 | 409,836 | 44 / 92 |
| Compact, direct lever | 12 | 409,452 | 42 / 90 |
| Compact, rapid reuse | 12 | 409,452 | 42 / 90 |

All 60 cycles passed in Java 26.3. The simulator matched all 2,048,244 ordered events and the sampled piston power masks.

The server used two positions, two panel materials and three uninterrupted cycles per case. The Java and simulator graders independently check the full grids, input actions, ordered writes, timings and movement bounds. The comparison also checks ordered event lists and per-tick piston power masks. The server checks passage collision, idle deadlines, initial setup and the absence of sampled entities. The first direct stone trial blocked passage on tick 10 of closure and cleared it on tick 88 of opening. Allow time for the remaining internal movement.

In disturbance trials, 24 uses of an isolated lever at (0,4,1) caused no further block write before the next input. This covers a single placement and timing pattern. Replacing the input lever with a one-tick repeater on the same attachment face shifted each tested signal by two game ticks. The only additional lever in the repeater fixture drove that repeater.

### Checking what faces the hallway

The [face check](../research/passive/hall_faces.py) visits every air cell in the settled passage. Outside the two mouths, each neighbor must be passage air or a full block of the chosen material. This checks 36 faces while open and 42 while closed in the short tunnel. It checks 84 and 90 in the extended tunnel. Closing adds two nine-panel faces and hides the middle ring. The check applies to the exact endpoint grids that the traces must match. Tests introduce glass in the front wall, rear wall and opening to check that a transparent panel or obstruction fails.

For an eye inside the passage, an oblique ray through the interior of a boundary face meets an opaque block or exits a mouth. This geometric check leaves client rendering, edge and corner artifacts, viewpoints outside the passage and the moving phases unverified. The harness installs specified states with updates suppressed. It does not establish hand construction, player reach, reload stability, orientation independence or a record.

## Reproduce

Use a fresh directory after building the release binaries and examples. The search checks for a STOP file beside the report between batches. To capture the server again, replace the replay argument and its path with `--archive` and a new archive path.

```sh
set -e
out=$(mktemp -d)
python3 -B research/passive/release_search.py "$out/search.json" --thin
cmp "$out/search.json" research/passive/thin_search.json
for mode in thin thin_core
do
    python3 -B research/passive/verify.py "$out/$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
    cmp "$out/$mode/report.json" "research/passive/$mode.json"
done
python3 -B research/passive/export_release.py "$out/export" --thin
cmp "$out/export/layers.json" discoveries/three-thin/layers.json
```
