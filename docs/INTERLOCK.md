# A sensor-free 3×3 door with two timed controls

**Six lever uses open the passage and four close it.** Two physical controls remain. The door occupies 11×9×1, or 99 cells, before adding the hallway. It cannot qualify for a [size record](https://github.com/Aves-Knoot/redlab/blob/main/docs/THREE_RECORDS.md). The experiment tests whether the floor and ceiling can work together without listening to vibrations.

## Tested timing and layout

The stone export is a closed snapshot of the first hallway trial. The door is at Z = 3 in an 11×9×7 fixture. Its panels span X = 4–6 and Y = 3–5. All positions are relative to the minimum corner.

| Control | Position | Initially | Opening ticks | Closing ticks |
|---|---|---|---|---|
| A, floor | 4,1,3 | On | 1, 19, 35 | 8 |
| F, side | 10,5,3 | Off | 2, 22, 42 | 1, 5, 11 |

Times are game ticks from the beginning of each transition. The harness uses the levers on the listed ticks, starting at 1. In the short trial, closing tick 1 is absolute tick 97, after 96 elapsed opening ticks. The next opening starts at tick 137, following 40 closing ticks. Longer trials add 24 ticks to each window. The last writes inside the mechanism were at opening tick 52 and closing tick 25 in the first stone trial. The timing precision requires scripted input.

The extra lever at (1,4,1) sits on glass and has no electrical path to the door. The harness toggles it on tick 68 of the opening window and tick 31 of the closing window. These are disturbance tests. The two columns below show the mechanism in the stone version.

```text
Y   Closed      Open
8   ++++++..... ++++++.....
7   #Gp##DDo#.. #Gp##ddo#..
6   t.o.#**dop# t.o.###dop#
5   #.E*###.#oF #.e#...##oF
4   t.e.###.w.. t.e#...#w..
3   #.e.###.w.. #.e#...#w..
2   t.oX#*#ww.. t.oX###ww..
1   #cboAUouo.. #cboAuouo..
0   .G.oooooo.. .G.oooooo..
    01234567890 01234567890
```

Lowercase e, w, u and d are sticky pistons by direction. Capitals show extended bases and * shows a head. Other symbols are # stone, G glass, X obsidian, o observer, b copper bulb, c comparator, t redstone torch, p dropper and + dust. Dots are air. An additional twelve stone cells per depth form the hallway on the three layers to either side of the door. The export contains 143 occupied cells including piston heads, 72 hallway blocks and the two disturbance test components. Its layers file gives the exact orientations, block states and stimulus sequence.

## Why the timing works

1. The earlier [four-switch assembly](https://github.com/Aves-Knoot/redlab/blob/main/docs/CANOPY.md) needed a manual pulse on the lower-right piston. A row of observers now copies every change of A with a 15-tick delay. An obsidian stop prevents a late floor push from breaking A's support. A separate observer drives the lower-left piston.
2. Each change of A also toggles a copper bulb. A comparator and three torches pass the change up the left side. The top torch changes nine ticks after A. This leaves six ticks before the floor pulse.
3. A pair of observers watches F and the adjacent dropper. Both outputs rise one tick after each click and fall two ticks later. One drives the side bank and the other handles the upper piston. Replacing either the upper observer or its watched dropper with stone prevented the tested closure.
4. The final revision replaces the lever support dropper with stone and removes one stone and one dust. F can then follow a regular 20-tick interval while opening. Closing still needs gaps of four and six ticks.

## Vanilla Java 26.3 evidence

Each fixture runs continuously for three cycles. All four experiments used two positions and two waiting intervals. The last experiment also tested both stone and quartz. The Java server and simulator matched on every ordered event and piston power sample. Each trace passed separate checks of lever use, timing, open and closed grids, the twelve frame cells, complete reset and in-box writes. Java also checked collision, settled deadlines, static issues and entity counts.

| Experiment | Mechanism box | Controls | Uses per cycle | Java cycles | Ordered events |
|---|---|---:|---:|---:|---:|
| [Floor relay](https://github.com/Aves-Knoot/redlab/blob/main/research/passive/interlock.py) | 7×9×1 | 3 | 18 | 12 | 70,308 |
| [Roof connection](https://github.com/Aves-Knoot/redlab/blob/main/research/passive/flight.py) | 9×9×1 | 2 | 16 | 12 | 149,940 |
| [Paired observers](https://github.com/Aves-Knoot/redlab/blob/main/research/passive/stagger.py) | 11×9×1 | 2 | 10 | 12 | 153,360 |
| [Trimmed with hallway](https://github.com/Aves-Knoot/redlab/blob/main/research/passive/landing.py) | 11×9×1 | 2 | 10 | 24 | 291,672 |

The hallway trials had 48 additional isolated lever uses. No block in the door layer changed from those uses through the end of the corresponding wait. These observations cover one disturbance location and timing. They do not establish immunity to all external events. The hallway was checked across its full depth. Angled visibility, survival construction, ordinary player interaction, repeater operation, other orientations and reloads remain unverified. The harness installs exact initial states, including extended pistons. Ordinary pasting may give different results.

## Reproduction

The [search](https://github.com/Aves-Knoot/redlab/blob/main/research/passive/interlock_search.py) and [results](https://github.com/Aves-Knoot/redlab/blob/main/research/passive/interlock_search.json) cover 860 simulator trials. Nine and ten ticks worked among 15 eligible delays for copying A to the roof. None of 75 attempts to remove two clicks from the same control within a transition passed on the first three layouts. The last timing grid found 42 successful schedules in 270 trials. Across the search, 56 cases went outside the test box. The search preserves those cases separately. None of these finite tests establishes a minimum.

With the release examples and binaries built, use a fresh output directory. Place a file named STOP beside the search output to terminate between batches. To repeat Minecraft capture, substitute `--archive` with a new destination for the replay option and argument.

```sh
set -e
mkdir .runs/floor-study
python3 -B research/passive/interlock_search.py .runs/floor-study/search.json
cmp .runs/floor-study/search.json research/passive/interlock_search.json
for m in interlock flight stagger landing
do
    python3 -B research/passive/verify.py ".runs/floor-study/$m" --mode "$m" --replay "evidence/exchange-$m.zip"
    cmp ".runs/floor-study/$m/report.json" "research/passive/$m.json"
done
python3 -B research/passive/export_landing.py .runs/floor-study/door.zip
```

The package contains Litematica, Sponge and structure files, the layers and materials, the hallway report and the archived hallway fixtures and traces. The exporter reimports all three formats and checks every occupied coordinate and block state against the stone fixture.
