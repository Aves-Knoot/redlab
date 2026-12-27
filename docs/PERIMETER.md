# Eight panels with one click

**One lever moves all eight outer panels and restores them on the next click. The center stone remains in place.** A separate experiment moves that ninth panel using six additional levers. Neither design qualifies under the [door rules](THREE_RECORDS.md).

| Vanilla Java 26.3 experiment | Test box | Levers | Clicks per cycle | Empty passage cells | Frame stones | Cycles |
|---|---|---:|---:|---:|---:|---:|
| Direct lever, stone and quartz | 7×8×1 | 1 | 2 | 8 | 12 | 24 |
| Wall lever on added stone | 7×8×2 | 1 | 2 | 8 | 12 | 12 |
| Repeater into added stone | 7×8×3 | 1 | 2 | 8 | 12 | 12 |
| Two droppers in the lower corners | 7×8×1 | 1 | 2 | 7 | 11 | 12 |
| Sliding piston with external controls | 7×8×3 | 7 | 38 | 9 | 12 | 12 |

## Timing the floor piston

[Layout and grader](../research/passive/perimeter.py) · [Receiver search](../research/passive/perimeter_search.py) · [Search results](../research/passive/perimeter_search.json) · [Java traces](../evidence/exchange-perimeter.zip) · [Scores](../research/passive/perimeter.json)

The three downward pistons share a lever above the middle one. This uses the same quasi-connectivity principle as the [imported e78k control](REDSTONEPEDIA.md). The lever is the only component above the seven-square mechanism in the direct test. It adds an eighth row to the project box. The alternative wall and repeater setups drive an extra stone at (3,7,0) and therefore require that eighth row even when excluding the device. The repeater drives that stone through the wall lever's attachment face. It does not test a repeater directly powering the piston in the original arrangement.

In both drawings X increases to the right and Y increases upward. Lowercase e, w, u and d mark sticky pistons facing east, west, up and down. Capitals mark extended bases and * marks a head. O is an observer, # is stone, R is an empty dropper, A is a lamp and L is the lever.

```text
Y   Closed      After one click
7   ...L...     ...L...
6   ..DDD..     ..ddd..
5   RO***OR     RO###OR
4   O#####O     O#...#O
3   e.###.w     e#.#.#w
2   e.###.w     e#...#w
1   O.#.#.O     O.###.O
0   RO#u#OA     RO#u#OA
    0123456     0123456
```


1. Observers at (1,5) and (5,5) watch the outer ceiling heads. Each powers a dropper. The upward-facing observer below each dropper pulses the two side pistons.
2. Observers below the side pistons pulse the bottom corners twice. A dropper responds quickly. A lamp stays lit between the pulses and turns off later.
3. The observers at (1,0) and (5,0) respond together at game tick 9. The left responds again at 13 and the right at 19. The floor piston extends at ticks 9, 14 and 19. Its three strokes pull, release and pull the bottom middle stone. The same three strokes on closing return it. The last write occurs at tick 23 in either direction. Repeater operation adds one game tick.

An identical dropper on each side loses the third stroke. In the simulator, testing both wait settings for all 25 ordered pairs of empty, dropper, note block, lamp and copper bulb gave 12 passes. All six successful pairs used a lamp opposite a dropper, note block or bulb. The chosen dropper and lamp pair needs no sculk sensor. The earlier [seven-panel one-click design](FORKED.md) had a vibration interference failure.

At both origins, each test used three cycles with 32 or 61 ticks per transition. The server and simulator agreed on all 181,212 ordered events and the piston power masks, including the two-dropper control. The grader checked the full grid at every deadline and the absence of writes at the center. The server found the 3×3 passage obstructed at every sample. Substitution covered all nine closed panels and the four static frame stones.

## Sliding a piston under the center

[Mechanical search and fixtures](../research/passive/pocket.py) · [Java traces](../evidence/exchange-pocket.zip) · [Scores](../research/passive/pocket.json)

The top lever and the right observer chain still operate five panels. The left and bottom circuits change. The drawing shows the mechanism at Z = 2. Six levers at Z = 1 and six supports at Z = 0 supply the remaining timing. Both the lever row and the additional depth count in the full box.

```text
Y   Closed      Open
7   ...L...     ...L...
6   ..DDD..     ..ddd..
5   .O***OR     .O###OR
4   .#####O     .#...#O
3   e.###.w     e#...#w
2   e.###.w     e#...#w
1   e#u*.w.     eu###w.
0   .u.U...     .u.u...
    0123456     0123456
```

The bottom piston at (3,0) first retrieves the panel above it. A short pulse from (0,1) pushes a stone, a retracted upward piston and the retrieved panel east. The traveling piston now sits at (3,1) and reaches the center. After it pulls the center down one block, the west-facing piston at (5,1) starts moving the assembly back. The piston at (1,0) lifts a stone out of the way. The mobile piston eventually parks at (1,1), outside the frame. The lower middle piston fills the last floor position. During closing the traveling piston also passes through the bottom row of the aperture.

Breadth-first search tracks the lower grid and whether a complete opening has been reached. It models completed strokes and a short pulse that releases a load. One control moves both left pistons. The search registered 4,056 states before returning a 28-action cycle, with the local opening at action 15. Without the short-pulse option it exhausted 161 states without a solution. Those counts apply only to the selected region, control sites and motion rules.

Two additional actions operate the ceiling and right side. Each short pulse takes two lever clicks one game tick apart. The 30 stages take 38 clicks per cycle. Both sites passed three cycles at each of 11 and 16 ticks per stage. The first open and reset deadlines were 176 and 330 ticks or 256 and 480 ticks. All 360 stage grids matched, with 65,268 ordered events and matching power masks. Java measured a walkable passage at each opening. Preset states, one orientation, no hallway and no reload limit the evidence. The next wiring problem is to provide the six remaining signals in the piston layer while preserving the timing of the left pair.

## Reproduce

Use the [pinned tools](../THIRD_PARTY.md) and fresh output paths. For new server captures replace each replay option with --archive and a fresh zip path.

```sh
set -e
cargo build --release --locked --example planar_drive --example control_trace
python3 -B research/passive/perimeter_search.py .runs/perimeter-search
cmp .runs/perimeter-search/report.json research/passive/perimeter_search.json
for mode in perimeter pocket
do
  python3 -B research/passive/verify.py ".runs/$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
  cmp ".runs/$mode/report.json" "research/passive/$mode.json"
done
python3 -B -m unittest discover -s research/passive
```
