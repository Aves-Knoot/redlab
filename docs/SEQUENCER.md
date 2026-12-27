# Generating the sliding-floor door's inputs

The [two-lever experiment](VALVE.md) cleared nine panels with 22 timed clicks. The [new controller](../research/passive/sequencer.py) generates the entire sequence from **one lever use to open and one to close**. The version with a stone passage passed six cycles in vanilla Java 26.3. Three independent disturbance trials all broke the closed state. The build is too large for the [size campaign](THREE_RECORDS.md).

[Download the test build](../discoveries/three-sequencer/README.md) · [Scoring code](../research/passive/verify.py) · [Regression tests](../research/passive/test_passive.py)

## Measurements

The dimensions cover the entire test circuit including levers and supports. The three-lever prototypes use different numbers of timed clicks. Only the last two full-cycle rows generate the entire sequence internally. A separate [9×11×6 relay](RELAY.md) remains much smaller.

| Circuit | Box | Volume | Closed / open cells | Opening / closing uses | Java cycles | Ordered events |
|---|---|---:|---:|---:|---:|---:|
| [Three pulses](../research/passive/triplet.json) · [capture](../evidence/exchange-triplet.zip) | 11×10×5 | 550 | 93 / 89 | 10 / 2 | 24 | 527,856 |
| [Automatic closure](../research/passive/branch.json) · [capture](../evidence/exchange-branch.zip) | 12×10×6 | 720 | 130 / 126 | 9 / 1 | 24 | 709,596 |
| [One lever](../research/passive/sequencer.json) · [capture](../evidence/exchange-sequencer.zip) | 24×10×29 | 6,960 | 700 / 696 | 1 / 1 | 12 | 1,185,198 |
| [Rerouted with walls](../research/passive/passage.json) · [capture](../evidence/exchange-passage.zip) | 24×10×29 | 6,960 | 1,034 / 1,030 | 1 / 1 | 6 | 577,887 |

**Reliability failure.** With the stone passage installed, one unrelated lever use on a glass support dislodged the stone at (4,4,0) to (3,4,0). The door input stayed untouched. The sensor at (2,3,0) activated on tick 2 for the test lever at (1,4,2) and tick 7 for the ones at (8,3,4) and (9,3,3). The grid still differed at tick 240 in all three cases. The tests preserve these failures as negative controls. [Scores](../research/passive/passage_noise.json) · [1,584 Java events](../evidence/exchange-passage_noise.zip)

## How it works

1. **Use both edges of one lever.** Two [observers](../research/passive/triplet.py) detect the trigger changing. The first drives the right bank directly. The second feeds short and long routes that rejoin at a repeater. Both opening and closing now start with pulses on game ticks 2–3, 6–7 and 12–13.
2. **Close the door from that same switch.** The lever support feeds a torch and a staircase of dust. Two [parallel repeaters](../research/passive/branch.py) let the floor signal rise before the slower path comes on, but hold it until both paths switch off. The floor changes on tick 10 during opening and tick 6 during closing. Of [1,125 simulated schedules](../research/passive/branch_search.json), eight passed a full cycle and repeated three times. The other 1,117 missed the open checkpoint. The search varied the auxiliary lever position, the second repeater delay, the first floor input, a group of three later floor inputs and the final right pulse. The hardware layouts were designed by hand, then the [search](../research/passive/branch_search.py) screened their timings.
3. **Generate the extra opening pulses.** The trigger also starts two banks of repeaters. Four comparators in subtraction mode receive the same signal through paths of different lengths. The rear input turns a comparator on. The later side input cuts it off. On closure the rear input falls first, so no additional pulses reach the door. The two banks take the place of the remaining timed lever uses. A two-game-tick final pulse disappeared in the failed timing variant. Widening it to four ticks restored the last pickup.
4. **Move the wiring behind the wall.** The first one-lever version put dust and a repeater in three wall positions at x = 7, y = 6, z = 2…4. The exported version reroutes that signal through z = 5 and fills all 336 face-adjacent wall positions behind the doorway with stone. The verifier checks that these cells never change.

### Measured transition ticks

Relative to each trigger action on tick 1, the following signals were checked separately on every cycle. A change includes both rising and falling edges.

| Signal | Opening | Closing |
|---|---|---|
| Floor repeater | 10, 78, 126, 136, 142 | 6 |
| Ceiling repeater | 40, 108, 156, 166, 172 | 36 |
| Direct observer | 2, 4 | 2, 4 |
| Right rear repeater | 6, 8, 12, 14, 82, 104, 174, 178 | 6, 8, 12, 14 |
| Last block write anywhere | 185 | 158 |

In the first stone-passage cycle at (0,100,0), Java reported a clear passage at tick 178 and the last frame change at 180. On closure, collision returned at tick 2 and the final panel and frame writes occurred at tick 42. These observations describe the tested fixture. They do not establish a safe minimum input interval.

## Test scope

The [Rust screen](../examples/physical_drive.rs) takes newline-delimited requests with a fixture, target open grid and alternating deadlines. It shares quiet placement with the trace runner. It checks lever use, writes sampled after each game tick, endpoint grids and pending block ticks. Only the later Java comparison checks the complete ordered events and power samples. Both traces receive independent scores. All 3,002,121 events agreed, including the three negative trials. The Java harness also checked support, idle deadlines, collision and operating entity samples.

The origins were (0,100,0) and (15,100,−1), in one orientation. Each positive fixture ran three cycles without restoring a snapshot. All opening waits were 240 ticks. Closing waits were 112 ticks for the prototypes and 224 for the one-lever versions. Longer runs added 32 to both waits. The three-pulse tests used final pulse starts 175 and 177. The automatic closure tests used 173 and 179. Both prototypes crossed the two schedules with both waits and both origins. The original one-lever version crossed both waits and both origins. The hallway paired the short wait with the first origin and the long one with the second.

The probe for the hallway checked collision from z = −3 through 31. The circuit and passage start at z = 0. Java used the harness's block interaction method. Remaining checks include normal player operation, both repeater and lever input, rotations, a quartz substitution, angled visibility, ordinary placement, reloads and independent review. The unrelated lever failures already preclude certification.

## Reproduce

Use the release examples and fresh output directories. For new [Minecraft tests](CONTROLS.md), replace each replay flag with the archive option and a new zip path. A STOP file in the search directory interrupts screening between batches.

```sh
set -e
cargo build --locked --release --bins --examples
python3 -B research/passive/branch_search.py .runs/branch-screen
cmp .runs/branch-screen/report.json research/passive/branch_search.json
for m in triplet branch sequencer passage passage_noise
do
    python3 -B research/passive/verify.py ".runs/replay-$m" --mode "$m" --replay "evidence/exchange-$m.zip"
    cmp ".runs/replay-$m/report.json" "research/passive/$m.json"
done
python3 -B research/passive/export_sequencer.py
```
