# One lower sequence for both directions

The five lower pistons can clear four stones and put them back using **the same 18 clicks on K**. This lets a future pulse generator repeat a fixed pattern without sensing whether the door is open. It still has to generate that pattern. The [6×9×1 rig](COUPLED.md) uses three levers and external timing. It does not qualify for either size record.

[Search](../research/passive/swap_search.py) · [Search results](../research/passive/swap_search.json) · [Full rig](../research/passive/swap.py) · [Java results](../research/passive/swap.json) · [Replay archive](../evidence/exchange-swap.zip)

## What the controller would have to do

The two upper levers F and H keep their original 12 opening clicks and six closing clicks. K starts on at (4,0). The table gives game ticks relative to the first lower action in each direction. Each number means one toggle. All rows use the same hardware.

| Lower timing | Open | Close | Total clicks including F and H per cycle |
|---|---|---|---:|
| Original | 1 4 6 10 14 18 22 23 25 28 | 1 3 8 9 12 14 | 34 |
| Repeat | 1 3 5 8 9 10 13 15 17 18 21 22 23 25 31 32 34 37 | Same as open | 54 |
| Change two delays | 1 4 6 10 14 18 22 23 25 28 | 1 5 7 11 15 19 23 24 28 31 | 38 |

The third row lengthens the first gap from three ticks to four and the eighth from two to four. Across all single-gap edits to lengths of one through eight ticks, zero of 63 worked. With two edits, 15 of 1,764 passed three consecutive simulated cycles. We tested the first of those 15 in Java.

## Searching from both ends

The [paired search](../examples/planar_drive/route/swap.rs) starts one simulation closed and another with the lower section open. The upper section stays closed in both. At each game tick it tries waiting or toggling the same lever in both simulations. A hit must exchange both complete grids. Paths that leave the box or lose lever support are rejected.

The search merges paired signatures containing blocks, relative scheduled ticks and moving payloads. These signatures omit some history, including torch burnout and exact scheduler ordering. When the search exceeds its width, it ranks pairs by mismatched blocks, a penalty for disturbing the upper section, click count and a deterministic variation based on the path. Neither a miss nor an unsuccessful edit proves impossibility.

| Maximum retained pairs | Click cap | Paired steps tried | Discarded by width | Outcome within 60 ticks |
|---:|---:|---:|---:|---|
| 350 | 26 | 35,038 | 12,242 | Best pair still differed at two positions in total |
| 1,100 | 30 | 76,261 | 23,931 | Both grids exchanged by tick 47 |

The successful path ended its clicks at tick 38. We replayed it continuously for three cycles with a 40-tick wait after each sequence. None of 153 ways to remove two toggles passed. One of 20 single-gap reductions passed, moving the final click to tick 37. All 19 further single-gap reductions and all 153 new pair removals failed.

## Full mechanism in Java 26.3

We restored the upper program and used actual lever interactions. Each row combines two origins, (0,100,0) and (15,100,−1), with three consecutive cycles at each. Deadlines are scheduled checks during the first cycle. They do not measure the earliest completion time.

| Program | Wait after K | Open deadline | Reset deadline | Cycles passed | Ordered events |
|---|---:|---:|---:|---:|---:|
| Repeat | 20 | 99 | 175 | 6 | 96,132 |
| Repeat | 40 | 119 | 215 | 6 | 96,132 |
| Change two delays | 20 | 90 | 160 | 6 | 74,436 |
| Change two delays | 40 | 110 | 200 | 6 | 74,436 |

All nine cells cleared, the passage collision check passed, the twelve rim cells contained stone and the full initial grid returned. The simulator agreed with Java on all 341,136 ordered events and piston power masks. Archive replay reproduced the report. These trials cover one orientation and scripted control. They leave automatic input, legal construction, hallway visibility, external interference and reloads unverified.

## Reproduce

Use the [pinned tools](../THIRD_PARTY.md) and fresh output directories. A STOP file in the search directory ends the run between bounded searches or batches. For a fresh server capture, replace the replay option and its argument with `--archive .runs/fresh-swap.zip`.

```sh
set -e
cargo build --release --locked --example planar_drive --example control_trace
python3 -B research/passive/swap_search.py .runs/swap-search
cmp .runs/swap-search/swap_search.json research/passive/swap_search.json
python3 -B research/passive/verify.py .runs/swap-replay --mode swap --replay evidence/exchange-swap.zip
cmp .runs/swap-replay/report.json research/passive/swap.json
```
