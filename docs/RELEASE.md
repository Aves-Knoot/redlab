# Automatic opening and closing with one lever

The [24×9×13 design](../discoveries/three-release/README.md) completed **36 cycles in vanilla Java 26.3**, including the repeater and disturbance trials. Each cycle uses one input to close and one to open. A single signal now operates the [seven-wide mechanism](CROWN.md) that previously needed twelve timed clicks.

The wiring still occupies 2,808 cells of bounding volume. The open snapshot has 571 occupied positions including 144 hallway blocks outside the mechanism plane. The rest of the box includes air. Neither the number of occupied positions nor the dimensions of the central mechanism alone are a record measurement.

## How the controller works

The [first automatic closing circuit](CROWN.md) restored the floor piston, but three panels stayed in the passage when the switch turned off. The missing operation was a timed sequence of changes to both the floor and the upper bank. The new controller produces a short signal only during closure and three more only during opening.

The lever sends the same change along pairs of repeater lines. Each pair reaches the rear and side of a comparator set to subtract. When both inputs are equal, the comparator is off. If the rear input rises first, the difference supplies a pulse on closure. If the side input falls first, the difference supplies a pulse on release. Each pulse ends when the slower line catches up. A separate steady signal holds the closed state.

The [first layout](../research/passive/release.json) used a dedicated timer to generate a second closing pulse. The smaller layout reuses the first comparator. An observer beneath it feeds four repeaters, supplying the missing signal at tick 22. The floor line now descends beside the same bank of timers and enters the door from the opposite side. Those changes reduced 27×9×17 to 24×9×13, saving 1,323 cells.

### Measured signals

Times are game ticks relative to the input click on tick 1. A plus sign marks a rising edge and a minus sign a falling edge. The positions refer to the [stone export](../discoveries/three-release/open.litematic). The test checks every edge on every cycle.

| Output | Position | Closing | Opening |
|---|---|---|---|
| Upper repeater | 7,7,4 | +16 −20 +34 | −34 +58 −62 +68 −88 |
| Extra side pulse | 7,5,4 | +22 −24 | None |
| Lower repeater | 2,1,5 | +34 | −34 +56 −78 |
| Floor observer | 6,1,4 | +52 −54 | +52 −54 +74 −76 +96 −98 |

The first stone trial blocked passage on closing tick 18. The passage became walkable on opening tick 108. The last recorded block writes occurred on closing tick 82 and opening tick 110. Waiting for the last internal write matters even when the opening looks clear.

## Verification

| Controller | Cases | Cycles | Ordered events |
|---|---:|---:|---:|
| [27-wide, local lever](../research/passive/release.json) | 4 | 12 | 679,800 |
| [24-wide, local lever and disturbance tests](../research/passive/release24.json) | 8 | 24 | 1,278,192 |
| [24-wide, external repeater](../research/passive/release_feed.json) | 4 | 12 | 639,180 |

The simulator and Java agreed on all 2,597,172 ordered events and every sampled piston power state. Both traces were scored against explicit open and closed grids including controller state. Java checked collisions, idle deadlines, static issues and entity counts. Every open deadline had a clear passage. Every closed deadline had nine panels. No hallway block changed outside the door plane, and all sampled entity counts were zero.

Each layout was tested at two origins with stone and quartz. Three cycles ran continuously per case. The shorter schedule waited 96 ticks for closure and 120 for opening. The longer schedule added 24 ticks to each. The assignment of waits was paired with material and site. These are finite tests of one orientation.

- **Disturbance.** Four additional small-layout cases added an isolated switch at (0,4,1) on glass. The harness toggled it on closing tick 88 and opening tick 112. None of the 24 toggles produced any other block write through the end of the corresponding wait. This tests one position and two phases.
- **Repeater.** The local switch stayed off. A lever at (24,7,4) drove a one-tick repeater at (23,7,4) into the side of the local switch's support. The 25-wide test fixture includes that external source. Each monitored output shifted by exactly two game ticks. The last writes shifted to closing tick 84 and opening tick 112.
- **Limits.** The harness installed the initial states and used scripted lever interactions on a stock server. Human operation, survival construction, cold restarts, angled views and full location and orientation coverage still need testing. The controller is an experimental reference for reducing the circuit. It does not qualify for a size record.

## Search and reproduction

The [timing search](../research/passive/release_search.py) varied five parameters of the physically wired small controller. Each row in the [results](../research/passive/release_search.json) lists lower pulse offset, lower width, short upper offset, long upper offset and long upper width in redstone ticks from the steady change. The short upper pulse stays two redstone ticks wide. Twelve of 243 settings passed three simulated cycles. The other 231 missed the first open target at game tick 216. In every successful setting the short upper pulse starts one redstone tick after the lower pulse and the long upper pulse starts six after it. This is a property of the sampled grid. Only the exported setting (11, 11, 12, 17, 10) was promoted to Java.

Build the release examples and binaries first. A STOP file beside the search output interrupts between batches. Replace the replay option and filename with `--archive` and a new archive path for a fresh Java run.

```sh
set -e
out=$(mktemp -d)
python3 -B research/passive/release_search.py "$out/search.json"
cmp "$out/search.json" research/passive/release_search.json
for mode in release release24 release_feed
do
    python3 -B research/passive/verify.py "$out/$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
    cmp "$out/$mode/report.json" "research/passive/$mode.json"
done
python3 -B research/passive/export_release.py "$out/export"
cmp "$out/export/layers.json" discoveries/three-release/layers.json
```
