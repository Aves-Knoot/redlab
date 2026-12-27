# Moving the floor in a 7×7×1 test rig

**All nine panels clear and the mechanism resets in vanilla Java 26.3. Five levers and 28 scripted clicks disqualify it.** The [door rules](THREE_RECORDS.md) require one use to open and another to close. The tested box encloses the switches, supports and every observed block change. Its volume is 49. There is no automatic controller in that measurement.

[Fixture generator](../research/passive/shuttle.py) · [Java evidence](../evidence/exchange-shuttle.zip) · [Results](../research/passive/shuttle.json) · [Timing search](../research/passive/shuttle_search.py) · [Search results](../research/passive/shuttle_search.json)

## Layout

View along Z, with the passage at X and Y coordinates 2 through 4. A, B, T, F and X are levers. The code calls T lever E. Arrows > and < represent ordinary pistons. Letters e, w, u and d are sticky pistons with capitals for extended bases. Asterisks are heads, # is stone, G glass, H obsidian, + dust, O an observer and S an east-facing calibrated sculk sensor.

```text
Y   Closed     Open
6   #++DDT.    #++ddT.
5   B##**D#    B####d#
4   E*###*F    e#...#F
3   E*###.w    e#...#w
2   E*###.w    e#...#w
1   H>#*#w<    H>###w<
0   XGAUOuS    XGAuOuS
    0123456    0123456
```

The [previous rig](CORNER.md) used an eighth row for one test lever. Its sticky piston had to pull a floor stone one way and release it on a short pulse in the opposite direction. Here an ordinary piston on each end handles one direction. The sensor at (6,0) triggers the right piston. Obsidian behind the left piston supports X and blocks unwanted travel. In the simulator, substituting stone for the sensor fails the opening.

At tick 20, X pushes the floor stones east. At 35, the lift moves a stone and a sideways sticky piston up together. The sideways piston pulls the center panel across. The top mechanism then pushes the column back down. X releases at 54 and A lowers the bottom middle panel at 74. The sensor activates at 77 and the right piston pushes the floor west at 78. This frees the lift to retrieve the sideways piston. The last pair of F clicks pulls the remaining two right panels out of the passage.

| Lever | Initially | Opening ticks | Closing ticks |
|---|---|---|---|
| B | On | 1 | 10 |
| A | On | 2, 33, 74, 83, 91 | 7 |
| X | On | 3, 20, 54 | 8 |
| F | Off | 4, 6, 36, 39, 102, 109 | 1, 2, 4, 6, 11, 12 |
| T | On | 25, 49, 101 | 9 |

## Verification and limits

Java and Tickwright agreed on all 75,720 ordered events and the per-tick power masks. Four cases covered two origins and two pairs of opening and closing deadlines, 144/64 and 168/88 game ticks. Each ran three cycles from preset block states. All 12 openings had nine empty cells, twelve stone frame positions and a walkable passage. Each closing restored the full grid. The closed and open states contained 46 and 39 occupied cells respectively, including piston heads.

The final non-sensor writes occurred at ticks 111 and 14 relative to each transition. The sensor returned to inactive at ticks 126 and 24. It can hear outside vibrations. Interference tolerance, survival placement, hallway visibility, other orientations, repeater input and persistence remain unverified.

## How much control can be shared?

In simulation, removing two clicks of the same lever during a single transition produced 43 mismatches and three movements outside the box across all 46 choices. Moving one opening click by up to eight ticks to an unused positive tick produced 101 passes, 113 mismatches and five escapes. Searching for two fewer clicks on one lever at a time also failed for A, X, T and F on opening and F on closing. The bounded search discarded some paths, so this establishes no lower bound.

B and T can share one timing sequence in simulation. Toggle both at 34, 92 and 97 on opening and at 22 on closing, with all other schedules unchanged. Both within-tick orders passed three cycles at each wait setting. This reduces five schedules to four but raises the count to 30 individual lever uses. The two switches still need a physical connection. Only the original 28-click schedule has Java evidence.

## Reproduce

Use [pinned dependencies](../THIRD_PARTY.md) and fresh output directories. A STOP file in the search directory halts between batches. To capture fresh server traces, replace the replay option with --archive and a new file path.

```sh
set -e
cargo build --release --locked --example control_trace --example planar_drive
python3 -B research/passive/shuttle_search.py .runs/shuttle-search
cmp .runs/shuttle-search/report.json research/passive/shuttle_search.json
python3 -B research/passive/verify.py .runs/shuttle --mode shuttle --replay evidence/exchange-shuttle.zip
cmp .runs/shuttle/report.json research/passive/shuttle.json
python3 -B -m unittest discover -s research/passive -k shuttle
```
