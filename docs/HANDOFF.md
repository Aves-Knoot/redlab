# All nine panels and their test levers in 54 cells

The [three-switch follow-up](COUPLED.md) replaces half the levers and tests one-input configurations.

**A 6×9×1 rig opens and closes a three-by-three stone panel with six levers.** Its controller is still an external script. The shortest tested input list takes 46 empty-hand lever interactions for one open and close cycle. The [record rules](THREE_RECORDS.md) call for one device and one interaction per transition. A functioning one-input door of this size remains an open problem.

[Fixtures and schedules](../research/passive/handoff.py) · [Route search](../research/passive/handoff_search.py) · [Java verifier](../research/passive/verify.py)

## Fixed pistons hand off the top stone

The [previous opposed stacks](THROUGH.md) parked a stone by moving one of the storage pistons itself. The actuator that moved it occupied the end of the right column. Three side panels still needed a lever behind that column.

Turn the assembly upside down and replace the shuttle with two fixed sticky pistons facing each other. They sit at (0,6) and (4,6) in the diagram. In the 50-click test at eight ticks per stage, the first pushes a stone to (2,6) by tick 22. The opposite piston pulls it to (3,6) by tick 28. That leaves room for the upper stack to retract the next stone. Both ends of the right column now have room for a lever, directly above and below the three side pistons. The upper switch reaches the middle piston through quasi-connectivity.

The drawing shows the six-lever layout. X increases eastward. All blocks have Z = 0. Lowercase letters are sticky pistons facing east, west, up and down. W denotes the extended west-facing base and * its head. A hash is stone, G glass, X obsidian, t a wall torch and a dot air. Other capital letters are lever names.

```text
Y   closed    open
8   GdRG..    GdRG..
7   Fdd..G    Fdd..G
6   e...wH    e###wH
5   ####.w    #...#w
4   ####.w    #...#w
3   ####.w    #...#w
2   X..*WL    X###wL
1   .uut#G    .uut#G
0   GZu.K.    GZu.K.
    012345    012345
```

| Lever | Attached to | Role |
|---|---|---|
| F | Glass above | Upper front piston and left storage stroke |
| R | Glass to the east | Upper rear piston and adjacent single piston |
| H | Glass above | Two right-side panels and upper storage |
| L | Glass below | Lowest right-side panel |
| Z | Glass to the west | Lower rear piston and adjacent single piston |
| K | Stone above | Lower storage and inverted front drive |

K starts on. The stone over it supports a wall torch pointing west. The torch drives the lower front beside it, then through a stored stone when the front has moved up. Directly powering the support also powers the storage piston above. The obsidian and occupied row block an unwanted stroke. All six switches return to their initial states at the open and closed deadlines.

## How the sequence was found

The [route enumerator](../examples/planar_drive/route.rs) tries individual lever changes, short pulses, ordered pairs and selected short waits in cloned Tickwright worlds. The design, target positions and possible controls for each section were chosen by hand. The search merges states with identical block grids and the same last short delay for moving states. Pending events can differ, so a failed search does not prove impossibility.

For the original nine-lever layout the reproducible search tested 33,344 transitions and connected 12 prescribed panel layouts. Its 35-stage solution passed 36 complete grid checks in three continuous simulator cycles. The separately captured 37-stage schedule splits the simultaneous upper bank switches into four individual changes. Both use 56 clicks. The six-lever version combines the top storage and bank commands, reuses the rear drive on the upper pair and replaces a lower switch with timed K and Z actions. Its 32 stages include one- and two-game-tick intervals. The test devices are genuine in-game levers. The harness still handles their timing and access.

The [input reduction](../research/passive/prune.py) first holds each switch fixed for a separate trial with the other inputs unchanged. All six trials miss the first open grid. Next it removes an entire one-tick pulse or two consecutive opposite changes to one lever, while retaining the time slots. The three passes tried 33, 32 and 32 edits. Two options passed in the first round, one in the second and none in the third. Removing a closing pulse on F and an opening pulse on R left 46 clicks. The final captured schedule drops the two empty slots as well. The search is greedy. Changing the layout or retiming several levers could eliminate another input.

## Evidence limits

Both physical layouts use raw closed states with one settling tick. Neither demonstrates survival placement. At each of two positions, one across a chunk boundary, each schedule ran three cycles for each of three ordinary stage durations. The open grid includes the twelve frame stones. The checks require a clear aperture, native passage collision, no sampled entities, all writes inside the box, exact reset and agreement on all ordered events and piston power masks. The scripted schedules are checked at the two endpoints per cycle. Intermediate timing comes from the traces.

| Java 26.3 evidence | Occupied closed, including heads | Cycles | Ordered events | First open and reset deadlines at 8 ticks |
|---|---:|---:|---:|---|
| [Nine levers](../evidence/exchange-handoff.zip) | 43 | 18 | 126,000 | 153 and 270 |
| [Six levers](../evidence/exchange-six.zip) | 39 | 18 | 124,938 | 137 and 236 |
| [Six levers with two pulses removed](../evidence/exchange-trim.zip) | 39 | 18 | 117,342 | 129 and 220 |

These deadlines are scheduled observations. The trials cover one orientation. Construction, angled visibility, full hallway, quartz substitution, arbitrary holds, reloads and external disturbances remain untested. Of the 15 initially empty cells, eight receive block writes during operation. In all six trials of the shortened schedule the seven untouched cells were (0,1), (3,0), (3,7), (4,7), (4,8), (5,0) and (5,8). Their availability for wiring still depends on power and neighbor effects.

## Reproduce

Use the [pinned tools](../THIRD_PARTY.md) and fresh output paths. Creating STOP in the search directory stops before the next section. Replace --replay with --archive and a fresh archive path for a new server run.

```sh
cargo build --release --locked --example planar_drive --example control_trace
python3 -B research/passive/handoff_search.py .runs/handoff-search
python3 -B research/passive/prune.py .runs/handoff-search/prune.json
for mode in handoff six trim
do
  python3 -B research/passive/verify.py ".runs/$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
  cmp ".runs/$mode/report.json" "research/passive/$mode.json"
done
python3 -B -m unittest discover -s research/passive
```
