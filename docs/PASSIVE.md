# A passive observer and a shared switch on the 7×7 exchange

[Follow-up experiments](SINGLE.md) move all nine panels in a single layer and test a larger shared bank.

**The shared-switch rig below operates five pistons from one switch.** Six separate levers still need timed inputs. The 7×7 mechanism uses a second layer for wiring and tests, giving **7×7×2 = 98**. The independent [6×9 mechanism](ALTERNATIVE.md) also needs a second layer. Neither qualifies for a size record.

| Test rig | Box | Occupied when closed, including heads | Levers | Clicks per cycle | Java cycles with correct endpoints | Ordered events |
|---|---|---:|---:|---:|---:|---:|
| [Exchange](../research/passive/live.json) | 7×7×2 | 47 | 9 | 36 | 18/18 | 94,194 |
| [Shared switch](../research/passive/bank.json) | 7×7×2 | 49 | 6 | 30 | 36/36 | 232,200 |
| [Opposed stacks](../research/passive/opposed.json) | 6×9×2 | 47 | 11 | 64 | 36/36 | 223,086 |

Each row counts a different physical layout. The table includes the three physical experiments, separately from the software-driven timing search. Every operating stimulus in these archives is a lever use. The sequence of clicks is still supplied externally.

## Removing a forced pulse

In the [previous experiment](PLANAR3.md) software drove the observer at (4,0) directly. That observer watches the upward piston immediately to its west. The piston already moves when the lower bank changes, so it can act as a trigger if the panel moves at the right moment. Earlier tests left a stone one cell too far left during the handoff.

The [route search](../examples/planar_drive/route.rs) clones a Tickwright world and explores toggles, simultaneous pairs, one-tick pulses and short holds. It searches three sections separately. Each starts from a specified settled grid and uses up to eight actions and 2,600 queued or expanded states in total. The heuristic merges matching block grids and uses the latest short delay for unsettled states. It can merge different pending events. A missed path gives no impossibility result. The sections took 5,305, 186 and 9 simulated transitions.

The [Python driver](../research/passive/routes.py) parks the center bottom stone one block higher before the handoff. It combines the three routes and removes the observer from the programmable port list. Both the first route and the [retimed version](../research/passive/drive.json) passed 39 settled checks across three uninterrupted cycles. The [timing sweep](../research/passive/routes.json) tested 1,680 choices of relative switch timing and event order. Of these, 90 matched, 1,508 missed a checkpoint and 82 moved outside the plane. The sweep still uses three forced sources at other positions.

The physical test replaces those three sources with levers behind the mechanism. Glass supports avoid powering unwanted neighbors. The rear lever at (6,4,1) sits on glass at (6,3,1) where the support update can reach the rear actuator. The observer at (6,5,0) also runs freely. No power states are written by the harness after setup. We kept the five handoff durations at 3, 1, 2, 1 and 9 game ticks, and tested 7, 8 and 11 game ticks for each remaining stage. Each cycle includes 20 stages, with 13 complete settled-grid checkpoints. The first open deadlines were at ticks 86, 96 and 126. Reset deadlines were at ticks 121, 136 and 181. These are scheduled observations. The first stable times were not measured.

## Sharing the top and left banks

The left group first ran from a floor lever at (0,4,1) on stone. Two upper pistons shared a separate lever and support. Changing either group's timing to follow the other in simulation allowed them to share a physical connection. The remaining switch at (3,6,1) sits on the side of stone at (4,6,1). Dust descends westward in three steps from power 15 to 13. A target block at (1,5,0) draws the middle dust connection toward the mechanism. Without the target the upper left piston retracted during setup.

The closed view below looks along the depth axis. Each column is one block. X increases to the right. E, W, U and D are sticky pistons facing east, west, up and down. Asterisks are heads. Hashes are stone. L denotes a lever, O an observer, T a target, G glass and + dust.

```text
y   z=0       z=1
6   ...DD.L   ..+L#..
5   .T#**DO   .+#....
4   E*###.L   +#....L
3   E*###*W   #.....G
2   E*###.W   .......
1   ..#*#WW   .....GL
0   ..LUOU.   .......
    0123456   0123456
```

The 8-tick trial uses the following lever actions in the first 136 game ticks. For simultaneous events, use the exact ordering in the fixture. In the alternate timing the five-piston bank switches at 81 and 105 instead of 1 and 121.

| Lever (x,y,z) | Game ticks |
|---|---|
| 2,0,0 | 1, 9, 33, 37, 40, 57, 58, 73, 74, 121, 122, 129 |
| 3,6,1 | 1, 121 |
| 6,1,1 | 9, 17, 65, 66 |
| 6,4,1 | 25, 113 |
| 6,4,0 | 36, 39, 81, 89, 97, 98 |
| 6,6,0 | 49, 81, 105, 106 |

## Independent checks and limits

The [verifier](../research/passive/verify.py) uses Mojang's Java 26.3 server through the pinned Tickwright GameTest harness and a read-only observation agent. Each server trial starts with a raw closed grid and neighbor updates, followed by one settling tick. A synthetic test player performs the specified empty-hand interactions. The checks include lever survival at initialization, actual inputs, occupancy after construction of the test fixture, full grids at deadlines, write bounds, the open frame in the mechanical plane, a clear passage through both layers, native collision checks, entity absence, and exact reset. The Rust program independently replays the input and must agree on the full ordered event arrays and piston power masks. Archives include Java traces, fixture inputs, scores and digests. Replaying them regenerates the simulator output.

All 234 and 468 settled checks passed for the nine- and six-lever experiments respectively. Both used the same orientation and two positions, (0,100,0) and (15,100,−1). The second position crosses a chunk boundary. The [opposed-stack adapter](../research/passive/opposed.py) placed the supports beside the levers and eliminated three further levers using shared power. Its five distinct command sequences have eleven physical inputs. The six cycles with a four-tick stage and two-tick pulse missed stages 16 and 17 in every cycle. The other 30 cycles met all deadlines. The complete open grid at stage 15 and full reset at stage 24 passed in all cases.

The rigs have no self-contained controller. The two-layer tests do not demonstrate build order, survival reach, a finished hallway, every viewing angle, orientation independence or reloads. The different [one-lever prototype](RELAY.md) has stronger construction and persistence evidence at a much larger volume.

## Reproduce

Use the [toolchain](../THIRD_PARTY.md) from the repository root. Use new output paths for each command. The sweep checks for a STOP file between batches of 24.

```sh
cargo build --release --locked --example planar_drive --example control_trace
python3 -B research/passive/routes.py .runs/passive
cmp .runs/passive/drive.json research/passive/drive.json
cmp .runs/passive/routes.json research/passive/routes.json
python3 -B -m unittest discover -s research/passive
for mode in live bank opposed
do
  python3 -B research/passive/verify.py ".runs/replay-$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
done
```

For a new Java capture, replace the replay option with an archive destination. The three existing archives cover the [nine-lever exchange](../evidence/exchange-live.zip), [shared switch](../evidence/exchange-bank.zip) and [opposed stacks](../evidence/exchange-opposed.zip).

```sh
python3 -B research/passive/verify.py .runs/new-bank --mode bank --archive .runs/new-bank.zip
```
