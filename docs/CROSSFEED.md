# Sharing the ceiling switch with the left bank

The [one-click perimeter circuit](PERIMETER.md) and the [moving floor](SHUTTLE.md) now work together in three layouts. In the first vanilla Java 26.3 tests all **36 cycles** cleared the nine passage cells, filled the twelve stone frame positions, passed the collision check and restored the complete grid. This schedule still uses **four levers and 30 clicks**. A [follow-up with 48 more cycles](#copying-one-sequence-to-three-switches) tests how much timing the four switches can share. The [record rules](THREE_RECORDS.md) require one input with one action per transition.

[Layout and schedules](../research/passive/crossfeed.py) · [Timing search](../research/passive/crossfeed_search.py) · [Search results](../research/passive/crossfeed_search.json) · [Tests](../research/passive/test_passive.py)

| Ceiling layout | Occupied closed / open | Cycles | Ordered events | Java evidence |
|---|---:|---:|---:|---|
| Two downward pistons, two observers across the top | 44 / 40 | 12 | 90,432 | [Archive](../evidence/exchange-crossfeed.zip) · [Report](../research/passive/crossfeed.json) |
| Three downward pistons | 45 / 40 | 12 | 88,848 | [Archive](../evidence/exchange-crossfeed.zip) · [Report](../research/passive/crossfeed.json) |
| Two downward pistons, one observer across the top | 44 / 40 | 12 | 89,724 | [Archive](../evidence/exchange-crossfeedsolid.zip) · [Report](../research/passive/crossfeedsolid.json) |

The full test box is **7×8×1**. Only the top lever occupies the eighth row. The mechanism and all motion fit within 7×7×1 below it. The missing controller has no measured size. No competitive volume follows from this experiment.

## Layout and timing

View along Z. The last layout in the table is on the left. The three-piston ceiling is on the right. The remaining variant replaces the stone at (1,6) in the left drawing with an east-facing observer. Lowercase piston letters show direction. Capitals indicate extended bases and * marks a head. The arrows are ordinary pistons. L and l are active and inactive levers, O is an observer, R an empty dropper, G glass, X obsidian, # stone, S an ordinary sculk sensor and C a calibrated sensor.

```text
Y   Closed    Open       Closed    Open
7   ...L...   ...l...    ...L...   ...l...
6   R#ODDS.   R#OddS.    RODDDS.   ROdddS.
5   O##**dG   O####dG    O#***dG   O####dG
4   e.###.l   e#...#l    #####.l   ##...#l
3   e.###.w   e#...#w    e.###.w   e#...#w
2   E*###.w   e#...#w    E*###.w   e#...#w
1   X>#*#w<   X>###w<    X>#*#w<   X>###w<
0   LGLUOuC   lGluOuC    LGLUOuC   lGluOuC
    0123456              0123456
```

| Input | Position | Open in game ticks | Close in game ticks |
|---|---|---|---|
| T | 3,7 | 2 | 10 |
| F | 6,4 | 1, 3, 6, 7, 10, 11, 45, 49, 50, 65, 127, 135 | 1, 3, 5, 11, 13, 15 |
| A | 2,0 | 8, 39, 80, 89, 97 | 7 |
| X | 0,0 | 9, 26, 60 | 8 |

T replaces the two upper controls of the moving floor test. The leftmost downward ceiling piston triggers the observer on its west side. The signal travels through the dropper to the observer below it. In the two-piston ceiling this pulses the top two side pistons on the left. The three-piston ceiling instead pulls the upper left panel directly upward. The new sensor at (5,6) can operate both the piston below it and the ceiling piston to its west.

During the first opening the floor shifts east at tick 26. The west-facing piston reaches (5,3) at tick 43. F pushes it west, pulls it back and powers it again. At tick 52 the traveling piston extends toward the center. The upper sensor enters cooldown at tick 79. The piston retracts that tick and the center stone reaches (4,3) at tick 81. The piston returns to (5,1) at tick 103. The last right-side lever pulse retrieves the remaining side panels.

The server tried two origins and two pairs of wait settings, 152/88 and 176/112 game ticks, with three uninterrupted cycles per trial. These are sampling deadlines. Java and Tickwright agreed on all 269,004 ordered events and the per-tick piston power masks. The measurements cover preset starting states and one orientation. Both sensors may respond to outside vibrations. Interference, player access, quartz substitution, hallway visibility, survival placement and reloads remain unverified.

## What the timing search ruled out

The search fixed the lower switches and initially toggled T at tick 7. A bounded search over F recovered the twelve opening toggles above. Moving T to tick 2 removes the simultaneous action. The closing search found the six F toggles for the three-piston ceiling. The same schedule worked on all three layouts.

For each of the first two layouts the simulator tried 234 variations. Removing any two clicks from the same switch during one transition gave 56 grid mismatches and 38 escapes per layout. Of 132 distinct nonoverlapping times for T on opening, 78 worked with two ceiling pistons and 38 with three. Of six substitutions of stone per layout, only the observer at (1,6) in the two-piston ceiling could be replaced. The resulting third layout passed the separate Java run.

The three-piston layout also tried copying the timing of A to X or vice versa with delays of zero through fourteen ticks. Fifteen of the 30 closing searches reached the target. Fourteen of those paths used simultaneous actions and were set aside. The remaining path drove A at 17, 22 and 24 and X three ticks later. It passed continuous simulation at both wait settings after the standard opening. No physical delay circuit was installed.

None of the 30 opening searches succeeded within nine source clicks and 185 game ticks. They simulated 929,921 transitions and discarded 340,001 branches for the width limit of 100. Merging similar simulator states can lose additional solutions. This leaves room for a different delay on rising and falling edges or a filter that ignores short pulses.

## Copying one sequence to three switches

The fixed-delay search above kept the times of F and T unchanged. Shifting both of those schedules made it possible to open the door with matching pulse trains on the floor. A second experiment applied the same pulse train to the ceiling. The center stone cleared at tick 89 in the first opening of the three-switch timing test.

[Search code](../research/passive/floorcopy_search.py) · [Screen results](../research/passive/floorcopy_search.json) · [Fixture generator](../research/passive/crossfeed.py)

| Copied timing | Layouts | Clicks per cycle | Java cycles | Ordered events | Evidence |
|---|---|---:|---:|---:|---|
| Floor only | Two or three ceiling pistons with observer at (1,6) | 32 | 24 | 186,696 | [Archive](../evidence/exchange-floorcopy.zip) · [Report](../research/passive/floorcopy.json) |
| Floor and ceiling | Two ceiling pistons with either observer or stone at (1,6) | 36 | 24 | 223,596 | [Archive](../evidence/exchange-roofcopy.zip) · [Report](../research/passive/roofcopy.json) |

Each row used two origins, three cycles per fixture and deadlines of 176/112 or 200/136 game ticks. All 48 openings cleared the passage with twelve stones in the frame. The entire grid returned on each closure. Java and Tickwright agreed on the events and power samples. The harness still clicks all four levers individually.

### Reversing the order

| Input | Opening ticks | Closing ticks |
|---|---|---|
| X | 1, 32, 73, 82, 90 | 19 |
| T | 3, 34, 75, 84, 92 | 17 |
| A | 13, 44, 85, 94, 102 | 7 |
| F | 6, 8, 11, 12, 15, 16, 50, 54, 55, 70, 132, 140 | 1, 3, 5, 11, 13, 15 |

Each opening click on X is followed two ticks later by T and another ten ticks later by A. To close, A goes first, T ten ticks later and X after another two ticks. The floor-only test uses the same table except T changes just once per transition at tick 7 on opening and tick 10 on closing.

The simulator screened five selected combinations of delay and second X click, moving the last two X clicks and rejecting simultaneous inputs. Of 1,376 opening variants using the standard closure, twelve passed three cycles. Seven used a twelve-tick delay and five used sixteen. For the chosen twelve-tick opening, six of 88 closing variants passed. All six started with A. With the earlier 152-tick opening deadline the calibrated sensor was still in cooldown on both layouts. The longer waits allowed complete reset.

Of 48 timing variants that copied the floor sequence to T on opening, sixteen passed with the floor-only closing schedule. All sixteen used the two-piston ceiling. For Java we selected a two-tick delay from X and reversed the order on closing. This leaves two timing problems. The build has to produce the delays in both directions, and F still needs a separate signal. The tests provide target timings for those circuits. They establish no physical wiring or one-click solution.

## Reproduce

Build the release examples and use fresh output paths. The timing search checks for a STOP file in its output directory between batches. For fresh [server captures](CONTROLS.md) replace each replay flag with the archive option and a new zip path.

```sh
set -e
python3 -B research/passive/crossfeed_search.py .runs/crossfeed-screen
cmp .runs/crossfeed-screen/report.json research/passive/crossfeed_search.json
python3 -B research/passive/floorcopy_search.py .runs/floorcopy-screen
cmp .runs/floorcopy-screen/report.json research/passive/floorcopy_search.json
for m in crossfeed crossfeedsolid floorcopy roofcopy
do
    python3 -B research/passive/verify.py ".runs/replay-$m" --mode "$m" --replay "evidence/exchange-$m.zip"
    cmp ".runs/replay-$m/report.json" "research/passive/$m.json"
done
```
