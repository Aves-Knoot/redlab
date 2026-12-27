# Pulling the center panel with observer feedback

**The floor piston now triggers the moving piston without a dedicated switch.** In 12 vanilla Java 26.3 cycles the mechanism cleared the nine passage cells, filled the twelve frame cells with stone and returned to its complete initial grid. It needs five test levers, 32 opening clicks and six closing clicks. The [input rule](THREE_RECORDS.md) requires a single interaction for each transition. The 7×9×1 test box also exceeds both size targets.

[Mechanical search and fixture generator](../research/passive/glide.py) · [Vanilla traces](../evidence/exchange-glide.zip) · [Scores](../research/passive/glide.json)

## How the center moves

The [previous sliding piston](PERIMETER.md) used a dedicated lever behind the passage floor and another piston to push sideways from the left. Remove that side piston and start the search with the passage open. Breadth-first search finds a four-motion closure, then a 27-motion path from that closed state back to the same open grid. Those motions describe the lower and left mechanisms. The upper lever has its own action on each transition.

The layout below uses coordinates from the fixture. The mechanical search uses Y coordinates one lower, before adding the bottom observer row. Uppercase L marks an active lever and lowercase l an inactive one. Piston directions are e, w, d and u with capitals for extended bases. An asterisk marks a piston head. O marks an observer, R a dropper, X obsidian, G glass and # stone.

```text
Y   Closed    Open
8   ...L...   ...l...
7   ..DDD..   ..ddd..
6   GX***OR   GX###OR
5   L#####O   l#...#O
4   E*###.w   e#...#w
3   E*###*W   e#...#w
2   Gu#**WL   Gu###wl
1   luOULGG   luOulGG
0   ..OO...   ..OO...
    0123456   0123456
```

The traveling piston starts at (1,2). A short pulse lifts it, the left bank pushes it across, and the floor piston pulls it into (3,2). The observer at (3,0) watches the floor piston. A second at (2,0) watches the first, and a third at (2,1) watches the second and powers the stone above. This chain also fires during other floor movements. The obsidian at (1,6) stops the left column from being pushed too far. The right switch drives both the floor slider and the bottom piston of the right bank.

| Game tick in the first 16-tick spacing trial | Observed event |
|---|---|
| 225 | The floor lever turns off. |
| 227 | The traveling piston settles under the center and the first observer turns on. |
| 229 | The second observer turns on. |
| 231 | The third observer powers the stone. The traveling piston and left lift extend. |
| 233 | The center stone leaves (3,4). |
| 235 | The stone settles at (3,3). |
| 273 | The driver uses the next lever. |

Removing any one of the three bottom observers in simulation and substituting stone leaves the center panel in place at tick 272. Replacing the obsidian with stone instead produces the first sampled mismatch at tick 432. These substitutions were tested in the simulator at the first origin with 16-tick spacing.

## What the tests cover

Two origins and two nominal spacings of 16 and 19 game ticks produced four trials of three cycles each. A few actions overlap the previous motion to keep the moving piston out of the path of later observer pulses. The simulator and Java matched on 92,880 ordered events and the per-tick piston power masks. The grader compared 312 settled grids, including the center retrieval before the next switch action. It checked collision through the passage at each opening, rejected out-of-plane writes and checked each reset against the original grid.

The server starts from preset piston states and supplies all lever clicks. The tests omit a finished hallway, survival construction, reloads and a single player or repeater input. This experiment isolates a way to trigger the center panel. The [one-click perimeter circuit](PERIMETER.md) uses different side and floor controls and still leaves the center blocked.

Replay after building the release examples or use the [server prerequisites](CONTROLS.md) for a new capture. Use a fresh output directory for each run.

```sh
python3 -B research/passive/verify.py .runs/glide-replay --mode glide --replay evidence/exchange-glide.zip
python3 -B research/passive/verify.py .runs/glide-live --mode glide --archive .runs/glide-live.zip
```
