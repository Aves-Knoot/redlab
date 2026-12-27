# A 7×7 mechanism with five test levers

The mechanism moves all nine panels and restores the twelve-stone frame. **The working rig measures 7×8×1 including its lower test lever.** It needs 26 scripted lever uses for one open and close cycle. Removing that lever from the measurement leaves 7×7×1, including its stone support and all moving parts. Five independent inputs prevent a record comparison. Only a complete single-input design can use the [community measurement rules](THREE_RECORDS.md).

The [earlier assembly](SINGLE.md) needed an eighth column for two switches. Here one lever sits below the lower-right corner, and the upper-right lever drives several pistons. No vibration sensor or operating entity is required. The one external lever is still necessary for the tested timing.

[Fixture generator](../research/passive/corner.py) · [Timing search](../research/passive/corner_search.py) · [Search results](../research/passive/corner_search.json) · [Tests](../research/passive/test_passive.py)

## Layout and operation

Both views look along Z. The opening is at X = 2–4 and Y = 3–5. Letters A, B, C, T and F denote levers. T is called E in the code. The letters e, w, u and d are sticky pistons facing east, west, up and down. Uppercase piston letters denote extended pistons and asterisks show heads. Hashes are stone, + is dust, < is a repeater pointing west and O is an observer watching the piston to its west.

```text
Y   Closed     Open
7   #++DDT.    #++ddT.
6   B##**D#    B####d#
5   E*###*F    e#...#F
4   E*###.w    e#...#w
3   E*###.w    e#...#w
2   #<#*#ww    #<###ww
1   ##AUOu#    ##AuOu#
0   ......C    ......C
    0123456    0123456
```

C powers stone at (6,1). That block can activate both the upward piston next to it and the westward piston above it. A activates the center-bottom piston and indirectly controls the lift at (5,1) via the observer. On the first opening A changes at tick 1, the observer rises at tick 3 and C turns on at tick 6. With the lift in motion, the westward piston can extend. Earlier tests hanging C directly from the moving base lost the switch during extension.

The right middle piston now rests retracted when closed. There is air at (5,4). F powers the right bank and the stone above it, beside the downward-facing corner piston. The final one-game-tick pulse lets the sticky piston leave its load and retract. The last two right-hand actuators can now use F without a separate lever to hold one extended at closure.

| Lever | Location | Starts | Opening toggles | Original closing toggles | Faster closing toggles |
|---|---|---|---|---|---|
| A | 2,1 | On | 1 33 74 | 49 | 7 |
| B | 0,6 | On | 2 | 41 | 10 |
| C | 6,0 | Off | 6 12 65 66 | — | — |
| T | 5,7 | On | 25 49 81 | 9 | 9 |
| F | 6,5 | Off | 3 5 36 39 82 89 | 8 36 39 40 42 45 50 51 | 1 2 4 6 11 12 |

Times are game ticks relative to each transition window. Opening starts with a click on tick 1. The original closing window begins with seven idle ticks. Every click in each delivered sequence has its own tick.

## Search and failed control

The initial search incorrectly targeted stage 13 of the preceding design. A 22-click replay reached that grid and returned to the start. At tick 80 the Java traces for both locations and both waits still showed stones at (4,3), (4,4) and (4,5). The independent passage check rejected it. The target generator now takes stage 15 and checks all nine opening cells and all twelve rim cells before producing a trial. Negative tests corrupt each of those 21 positions individually.

The corrected opening waits one tick between releasing T and activating F at ticks 81 and 82. The closing search fixes the other levers and tries waiting or toggling F on each game tick. The first successful search included two extra A toggles at ticks 41 and 42. Removing them gives the original closing program in the table. Of 55 ways to remove another pair of toggles from a single lever within a transition, none passed three continuous cycles.

Retiming A, B and T made fewer F toggles possible. The next search used a 40-tick closing window with up to 405 retained states per layer. The simulation rechecked all programs without simultaneous clicks for three uninterrupted cycles. It selected the first program with the earliest last click. Pruning and incomplete state keys limit these conclusions to the tested programs.

| Maximum F toggles | Distinct settings | Simulated steps | Returned a path | No coincident clicks | Passed continuous replay without coincidences |
|---|---:|---:|---:|---:|---:|
| 4 | 174 | 156,715 | 0 | 0 | 0 |
| 6 | 174 | 255,536 | 113 | 21 | 21 |

## Vanilla Java 26.3

| Program and evidence | Clicks per cycle | Cycles | Opening settled | Closure settled | Ordered events |
|---|---:|---:|---:|---:|---:|
| [Original](../research/passive/corner.json) · [archive](../evidence/exchange-corner.zip) | 28 | 12 | 91 | 53 | 68,460 |
| [Faster](../research/passive/cornerfast.json) · [archive](../evidence/exchange-cornerfast.zip) | 26 | 12 | 91 | 14 | 64,812 |

The times count from the start of each window. Closure took 46 and 14 ticks respectively when counting from the first closing click, inclusive. For every transition the final write occurred on the listed tick, and the server stayed idle through the remaining hold. The native collision check passed from the final opening write through the opening deadline. All 47 occupied starting cells, including heads and test inputs, returned at closure. Only C occupied or received writes in row zero.

Each program ran at (0,100,0) and (15,100,−1) with three cycles per trial. The opening deadline was tick 96 or 120. Closing windows were 56 or 80 ticks for the original and 16 or 40 for the faster program. Java and Tickwright agreed on the ordered events and power masks. These are raw-state tests in one orientation. They leave construction, direct and repeater operation from one input, hallway renders, reloads and external replication open.

## Reproduction

Use fresh directories. The timing search checks for STOP between batches. Omit --replay and the archive path for a live server capture.

```sh
cargo build --release --locked -j 1 --example planar_drive --example control_trace
python3 -B research/passive/corner_search.py .runs/corner-search
cmp .runs/corner-search/report.json research/passive/corner_search.json
for mode in corner cornerfast; do
  python3 -B research/passive/verify.py ".runs/$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
  cmp ".runs/$mode/report.json" "research/passive/$mode.json"
done
python3 -B -m unittest discover -s research/passive -k test_corner
```
