# Lower timing through a repeater

**Two gap lengths suffice for the lower half.** A sequence of 20 changes, separated by either two or four game ticks, works in both directions. The same changes sent directly from a lever failed in the simulator. All three programs below opened and reset the full nine-panel rig in Java 26.3.

The rig still needs three scripted inputs. Its lower test lever and support add a seventh column. The resulting **7×9×1** test box exceeds the size target. The upper timing still includes one-game-tick gaps. A controller that produces these signals from a single action remains to be built.

[Search code](../research/passive/cadence_search.py) · [Timing results](../research/passive/cadence_search.json) · [Fixtures](../research/passive/cadence.py) · [Java report](../research/passive/cadence.json) · [Replay archive](../evidence/exchange-cadence.zip)

## Signal path

Start with the [three-lever mechanism](COUPLED.md). Keep F and H unchanged. Move the note block to (4,0) in place of K. A one-redstone-tick repeater at (5,1) points west into the original torch support at (4,1). A lever at (6,1) supplies its input. Both stand on stone. The lever and repeater start on and the note block is powered.

The downward-looking observer at (5,2) now reads the repeater. The eastward observer at (3,0) reads the note block. Each lower lever change at game tick T produced exactly one change of the repeater at T+1 on the test harness clock. We checked both the polarity and the tick of every output. The comparison in simulation mounted a lever directly on the east side of (4,1) at the former repeater position. All three first openings failed with the same relative click times. This comparison changes the component and update order. It does not isolate the cause.

## Programs

The numbers are game ticks, starting at the first lower click of each transition. The original upper sequence uses twelve clicks for opening and six for closing. The two shared programs repeat the same list for each direction.

| Program | Opening | Closing | Total clicks per cycle |
|---|---|---|---:|
| Split | 1 3 7 9 11 15 21 27 33 35 37 41 | 1 3 5 7 9 11 13 17 | 38 |
| Shared | 1 5 9 11 15 17 19 23 29 33 37 39 41 45 | Same as opening | 46 |
| Two gap lengths | 1 5 7 9 13 15 19 21 23 27 31 33 35 37 41 45 49 51 53 57 | Same as opening | 58 |

The [clocked search](../examples/planar_drive/route/clocked.rs) and [paired search](../examples/planar_drive/route/swap.rs) accept an optional increasing list of allowed gaps. With a list, the first toggle occurs at tick one. After each toggle the state key includes elapsed time because physically identical grids can allow different next steps. With no more input, a path can settle through the largest permitted gap and another ten ticks, subject to the horizon. Signatures still omit some internal history. The paired searches also discard states to limit memory. Replay is necessary and no search gives a minimum.

| Search | Allowed gaps | Horizon | Evaluations | Discarded by width | First accepted tick |
|---|---|---:|---:|---:|---:|
| Open | 2, 4, 6, 8 | 55 | 16,511 | 0 | 48 |
| Close | 2, 4, 6, 8 | 55 | 2,692 | 0 | 26 |
| Shared | 2, 4, 6 | 92 | 69,675 | 10,131 | 56 |
| Two gap lengths | 2, 4 | 92 | 85,094 | 9,298 | 68 |

The upper assembly stayed closed for this search. Every listed lower program passed three continuous simulated cycles at each of four waits of 15, 20, 25 and 40 ticks after the last toggle.

## Complete rig in Java

Each program ran at (0,100,0) and (15,100,−1) with waits of 20 and 40 game ticks. Each of the twelve trials ran three cycles without rebuilding. The times in the table are first-cycle deadlines for the two waits. They are upper bounds on the time needed to settle.

| Program | Opening deadlines | Reset deadlines | Full cycles passed | Repeater changes | Ordered events |
|---|---|---|---:|---:|---:|
| Split | 103 / 123 | 159 / 199 | 12 | 240 | 141,756 |
| Shared | 107 / 127 | 191 / 231 | 12 | 336 | 198,660 |
| Two gap lengths | 119 / 139 | 215 / 255 | 12 | 480 | 235,812 |

All nine passage cells emptied, all twelve rim stones were present and the native passage collision test passed at each opening. The whole starting grid returned at each reset. The server and simulator agreed on all 576,228 ordered events and piston power masks. Independent archive replay reproduced the report. Raw initial states, one orientation, scripted input and no installed hallway limit these results. This does not verify construction, player operation, reloads, visibility or a record.

## Could a repeating clock do the same work?

In simulation, neither the original K input nor the new repeater opened the lower section on any of 640 regular pulse trains per input. The sweep covered one through ten off/on pairs, varying each constant low and high duration from one to eight game ticks.

The [second sweep](../research/passive/cadence_period.py) varied a short pattern of gaps and repeated it. For patterns of three to five gaps, each gap could last two, four or six ticks. Patterns of six or seven gaps used two or four ticks. For a pattern of length N we stopped after N through 13 pairs, deduplicating identical input sequences. Of 4,551 unique programs on the repeater, 4,193 missed the first opening, 355 left the box and three opened but failed the first reset.

| Repeating gaps | Clicks to open | Attempts to close with a rotated pattern | Successful complete cycles with the separate eight-click closing program |
|---|---:|---:|---:|
| 2 6 2 | 18 | 0 / 45 | 3 |
| 2 6 2 | 20 | 0 / 45 | 3 |
| 2 4 2 2 4 4 2 | 20 | 0 / 105 | 3 |

The rotation test used every starting gap with one through fifteen pairs. Four of the last 105 attempts left the box. The [recorded trials](../research/passive/cadence_period.json) use the lower section only. They show that changing the stopping point and the starting phase failed for these patterns. Other rhythms, feedback and component placements remain open.

## Reproduce

Use [pinned dependencies](../THIRD_PARTY.md) and new directories. The two simulation searches check for a STOP file between trials or batches. For a new Java capture, replace the replay option and path with `--archive .runs/new-cadence.zip`.

```sh
set -e
cargo build --release --locked --example planar_drive --example control_trace
for name in cadence_search cadence_period
do
  python3 -B "research/passive/$name.py" ".runs/$name"
  cmp ".runs/$name/$name.json" "research/passive/$name.json"
done
python3 -B research/passive/verify.py .runs/cadence-replay --mode cadence --replay evidence/exchange-cadence.zip
cmp .runs/cadence-replay/report.json research/passive/cadence.json
python3 -B -m unittest discover -s research/passive
```
