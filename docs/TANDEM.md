# Two timing sequences for three physical levers

**The upper and lower assemblies can move together.** H and K now toggle at exactly the same times. They start in opposite states, so their signals are complements. F follows its own schedule. The [6×9×1 hardware](COUPLED.md) is unchanged. It still needs a way to distribute and generate the pulses from one action. No wire connects H and K in this test.

The shortest tested deadlines are tick **48** for a full opening and **88** for a complete cycle. The earlier sequential test used 80 and 123 with the same ten-tick final intervals. The new program uses 52 scripted clicks per cycle, up from 34. It reduces the number of independent timing sequences from three to two.

[Fixture generator](../research/passive/tandem.py) · [Java results](../research/passive/tandem.json) · [Replay archive](../evidence/exchange-tandem.zip) · [Timing search](../research/passive/tandem_search.py) · [Search report](../research/passive/tandem_search.json)

## Schedule and feedback

Tick one starts each transition. H at (5,6) and F at (0,7) start off. K at (4,0) starts on. Every number means a toggle. The two levers in the first row each receive every toggle in that row.

| Switches | Opening | Closing |
|---|---|---|
| H and K | 1 4 6 10 14 18 22 23 25 28 | 9 11 16 17 20 22 |
| F | 2 3 5 8 13 16 31 33 35 37 38 39 | 8 13 18 19 21 27 30 31 |

K uses the earlier lower timing with eight extra ticks before closing. Applying the same changes to H drives the right side and sends pulses across the top. The [clocked search](../examples/planar_drive/route/clocked.rs) keeps those changes fixed and tries waiting or toggling F every game tick. The simulation sees the whole rig, so an upper piston can obstruct or assist a lower movement. The search examined 6,949 opening steps and 6,815 closing steps, with no width pruning at 470 states per layer. It rejected eight opening steps and four closing steps for leaving the box.

The first solution failed three of six global switch orders in continuous simulation. F and H sometimes changed on the same tick, and F had to come after H. For each coincident F click, try another tick within four ticks of the original while avoiding collisions. One of five opening assignments passed. With that change in place, two of 92 closing assignments passed. The first passing combination reproduced all six orders. Removing any one pair of changes from either sequence failed in 154 tests. That local deletion test does not establish minimality.

## Vanilla replay

Each row aggregates two origins, (0,100,0) and (15,100,−1), and three cycles at each origin. The waiting interval includes the last input tick. The deadlines give upper bounds on completion times.

| Same-tick order | Final interval | First opening | First reset | Complete cycles |
|---|---:|---:|---:|---:|
| H then K | 10 | 48 | 88 | 6 |
| K then H | 10 | 48 | 88 | 6 |
| H then K | 24 | 62 | 116 | 6 |
| K then H | 24 | 62 | 116 | 6 |

All 24 cycles passed in Java 26.3. The nine cells cleared, the native passage collision test passed and all twelve rim positions held stone. All initial blocks and states returned on closing. Java and Tickwright agreed on 299,064 ordered events and every recorded piston power mask. The archived captures replayed to identical results. We tested raw starting states in one orientation. The rig lacks single-action control, construction checks, a hallway, visibility checks and reload evidence.

## Can one delayed signal do all three jobs?

The [delay sweep](../research/passive/lag_search.py) linked two levers and sent every toggle to the third with a delay from zero through six game ticks. Each lever took a turn as the delayed output. When multiple changes coincided, the delayed copy fired first, then the immediate outputs in F, H, K order. The [42 searches](../research/passive/lag_search.json) checked opening and closing independently. None reached its exact target with at most 16 source changes over 56 ticks.

| Delayed lever | Opening steps | Closing steps | Closest settled opening, wrong positions | Closest settled closing, wrong positions |
|---|---:|---:|---:|---:|
| F | 527,591 | 70,138 | 5 | 3 |
| H | 534,619 | 461,220 | 8 | 2 |
| K | 536,821 | 524,179 | 6 | 2 |

The search retains up to 850 states per tick. It pruned branches and can merge different histories, so the misses do not establish a general limit. A controller that selectively skips pulses or changes their durations is still worth testing.

## Checking apparent rest

A lower-only regression switches K at ticks 1, 4, 6, 8, 12, 15, 18, 21, 23 and 25. At tick 28 the center stone is still in the doorway, the pocket at (2,2) is empty, no piston is moving and no scheduled block tick remains. This partial grid appears to have settled. At tick 29 the storage piston at (4,2) extends and two moving blocks appear. A block event queued late in a tick can outlive the scheduled-tick check.

The route searches now tick a copy of each prospective solution without further input and require the same exact target again. The synchronized search also checks the next signature of apparently settled worlds before merging, tracks the fixed input schedule and pending delayed toggles, and rejects paths that break lever supports. This catches the transient above. One extra tick cannot exclude longer hidden delays. Continuous replay and independent server checks remain essential.

## Reproduction

Use [pinned tools](../THIRD_PARTY.md) and fresh run directories. A STOP file in a search directory ends the run between batches. To regenerate the Java archive, replace the replay option and file with `--archive .runs/tandem-new.zip`.

```sh
set -e
cargo build --release --locked --example planar_drive --example control_trace
for name in tandem_search lag_search
do
  python3 -B "research/passive/$name.py" ".runs/$name"
  cmp ".runs/$name/$name.json" "research/passive/$name.json"
done
python3 -B research/passive/verify.py .runs/tandem-replay --mode tandem --replay evidence/exchange-tandem.zip
cmp .runs/tandem-replay/report.json research/passive/tandem.json
python3 -B -m unittest discover -s research/passive
```
