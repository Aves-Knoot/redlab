# A single ceiling switch for the 7×7 mechanism

The [earlier rig](CORNER.md) used separate controls for the left bank and ceiling. Two new layouts use a single ceiling switch once to open and once to close. **The complete door still needs four switches, 14 clicks to open and eight to close.** All actuators, supports and moving blocks stay inside 7×7×1. The upper and lower levers extend the tested box to 7×9×1. These experiments do not qualify for a record under [the input rule](THREE_RECORDS.md).

[Layouts](../research/passive/canopy.py) · [Java captures](../evidence/exchange-canopy.zip) · [Report](../research/passive/canopy.json) · [Timing search](../research/passive/ceiling_search.py) · [Search results](../research/passive/ceiling_search.json)

## How it works

View along Z. A, C, F and T are the test levers. Lowercase e, w, d and u are sticky pistons facing east, west, down and up. Uppercase indicates extension. An asterisk is a piston head, # stone, o an observer, p a dropper and < a westward repeater.

```text
    Three down      Two down
Y   Shut    Open    Shut    Open
8   ...T... ...T... ...T... ...T...
7   poDDDo# podddo# pooDDo# pooddo#
6   o#***d# o####d# o##**d# o####d#
5   #####.F ##...#F e.###.F e#...#F
4   e.###.w e#...#w e.###.w e#...#w
3   E*###.w e#...#w E*###.w e#...#w
2   #<#*#ww #<###ww #<#*#ww #<###ww
1   ##AUou# ##Auou# ##AUou# ##Auou#
0   ......C ......C ......C ......C
    0123456 0123456 0123456 0123456
```

T sits on the center downward piston. When the ceiling moves, the observer at the right end watches the piston immediately to its west and powers the stone at X=6. The downward piston at (5,6) returns the moving assembly to its lower position. At the left end the dropper changes state, which the observer below it detects. The left bank pulls panels into the open frame. In the second layout another observer takes the place of the leftmost ceiling piston and the top left panel moves sideways.

| Lever | Initially | Opening ticks | Closing ticks |
|---|---|---|---|
| A | On | 1, 33, 74 | 7 |
| F | Off | 3, 5, 36, 39, 82, 89 | 1, 2, 4, 6, 11, 12 |
| T | On | 49 | 9 |
| C | Off | 6, 12, 55, 56 | — |

The second C pulse starts six game ticks after T. With the other clicks fixed and a one-tick pulse, only tick 55 passed among ticks 50 to 72 in either layout. Removing any single pair of clicks from one lever within a transition failed all 39 tests per layout. These are simulator screens, with three cycles required to pass. They do not establish a minimum.

## Comparison with a wired ceiling

A [six-dust roof](../research/passive/roofline.py) connected the old left switch to the three downward pistons first. It occupies a full extra row. Here B at (0,6) replaces T, switching on opening ticks 2, 49 and 70 and closing tick 9. C uses ticks 6, 12, 65 and 66. A and F are unchanged. The wired roof needs 24 clicks per cycle. The final B release succeeded on ticks 67–73 or 75–77 in the tested window. Tick 74 was occupied. Waiting until tick 81 left two stones in the passage in simulation. [Java captures](../evidence/exchange-roofline.zip) · [Report](../research/passive/roofline.json)

## Evidence and limitations

Each layout ran at two origins with two waiting periods for three continuous cycles per fixture. The Java 26.3 server and simulator agreed on all ordered events and sampled powers. Each open checkpoint required a clear passage, the twelve-stone border and an exact grid match. Closure required all nine panels and a complete reset. The entity probe stayed empty.

| Layout | Java cycles | Recorded events | Clicks per cycle |
|---|---:|---:|---:|
| Wired roof | 12 | 113,496 | 24 |
| Three down | 12 | 55,272 | 22 |
| Two down | 12 | 56,868 | 22 |

A separate simulator probe tried replacing C with observers below the mechanism. The last observer pointed down at (6,0) and powered the floor piston above. Varying the starting column from 2 to 5 and retiming the ceiling and side bank gave 1,560 opening mismatches. Another 11,264 early and late timing attempts gave 10,496 opening mismatches and 768 missing-output errors. The errors remain ungraded. These exploratory trials have no Java confirmation. A useful next test is to separate the floor pulse from the lift changes so the first pulse can pull a block and the later one can release it.

The compact layouts use no vibration sensor. The tests do not establish full hallway visibility, resistance to disturbance, reload behavior, legal survival assembly or single-input operation.

From the repository root with the [local build](../README.md) ready, use fresh output directories.

```sh
python3 -B research/passive/ceiling_search.py /tmp/ceiling-search.json
for m in roofline canopy
do
    python3 -B research/passive/verify.py "/tmp/replay-$m" --mode "$m" --replay "evidence/exchange-$m.zip"
done
```

For a fresh Java capture replace the replay option and its path with `--archive "/tmp/new-$m.zip"` and use a new output directory. A file named `STOP` beside the search output stops the timing search between batches.
