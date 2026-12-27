# Three switches inside the 54-cell mechanism

**The upper and lower assemblies now share enough wiring to use three levers instead of six.** Java 26.3 verified 36 cycles of this layout. Each cycle still needs 34 scripted clicks. The size target applies to a door that opens from one interaction and closes from another. This rig tests motion and signal transmission.

[Layout and timing](../research/passive/coupled.py) · [Java trials](../research/passive/coupled.json) · [Replay archive](../evidence/exchange-coupled.zip)

## What changed

Both drawings look along Z. X increases eastward. The twelve sticky pistons are shown by their direction letters. W is extended and * marks its head. F, H and K are levers. Hashes are stone, G glass, X obsidian, N a note block, t a wall torch and + dust. The four O symbols are observers. The two < symbols are repeaters.

```text
Y   closed    open
8   Gd#<<#    Gd#<<#
7   FddGGO    FddGGO
6   e...wH    e###wH
5   ####.w    #...#w
4   ####.w    #...#w
3   ####.w    #...#w
2   X..*WO    X###wO
1   +uut#N    +uut#N
0   #OuOK.    #OuOK.
    012345    012345
```

- **Upper stack.** The [upper circuit](UPPER.md) eliminates R. The observer at (5,7) watches H below it. A pulse goes up into stone and west through two repeaters.
- **Lower side.** The observer at (5,2) replaces L. It watches the note block at (5,1) beside the torch support. Switching K changes the note block's power. Only some of those changes produce separate pulses. A downward-looking observer sends those pulses up to the lowest right panel.
- **Lower stack.** The observer at (3,0) reads K to its east and pulses the rear piston to its west. The observer at (1,0) watches that same piston. It drives stone at (0,0), then dust at (0,1), in place of Z. K also controls the adjacent storage actuator and the wall torch. Timed changes of K alone can now operate all five lower pistons.

There are 45 occupied cells when closed, including a piston head. In the six-by-nine rectangle, only (5,0) starts empty and receives no write over the cycle. Keeping it free of accidental power and block updates is a separate constraint.

## Discovering the timings

The [side experiment](../research/passive/edge.py) used the earlier six-switch layout and removed L. For each of five detector targets the [search](../research/passive/coupled_search.py) changed one of six opening durations to one through eight ticks. Of the 240 simulations, 222 failed opening and 12 failed reset. Six passed. A note block, empty dropper or iron trapdoor worked when the shortened interval was three game ticks at either of two positions. All six options also passed the [server tests](../evidence/exchange-edge.zip) at two positions and two ordinary delays, giving 72 cycles and 512,688 ordered events. The integrated circuit uses the note block with a new timing sequence.

The [clocked search](../examples/planar_drive/route/clocked.rs) isolates the lower assembly while the upper panels stay closed. At each game tick it tries waiting or toggling one real lever. The search keeps a bounded number of states per layer. Its fingerprint includes the grid, moving piston payloads and progress, and relative scheduled ticks. It can conflate worlds with different torch histories, entity ordering or other hidden state. The search also drops over-budget states. Every successful timing needs continuous replay from the beginning.

| Search | Click allowance | Layer limit | Simulated transitions | Dropped for width | Left bounds | Result |
|---|---:|---:|---:|---:|---:|---|
| Open | 6 | 950 | 4,024 | 0 | 0 | Miss |
| Open | 8 | 950 | 12,350 | 0 | 4 | Miss |
| Open | 10 | 950 | 26,147 | 297 | 18 | Reached at tick 33 |
| Close | 16 | 900 | 6,573 | 209 | 0 | Reached at tick 17 with six clicks |

Opening allowed up to 48 game ticks and closing allowed 45. The [search report](../research/passive/coupled_search.json) includes click lists and representative failures. Independent initial states were used to find the two sequences. The integrated tests ran three cycles without rebuilding.

## Integrated checks

In the shortest tested schedule the first complete open deadline is tick 80 and reset is at 123. These are deadlines. The actual earliest stable transition may precede them. The full sequence below uses ticks relative to the start of the first cycle. K starts on. During simultaneous inputs F is first at tick 10 and H is first at tick 15.

| Lever | Open | Close |
|---|---|---|
| F (0,7) | 1, 9, 10, 15, 21, 24, 36, 37 | 81, 82, 92, 93 |
| H (5,6) | 10, 15, 25, 28 | 89, 90 |
| K (4,0) | 44, 47, 49, 53, 57, 61, 65, 66, 68, 71 | 101, 103, 108, 109, 112, 114 |

The Java tests use two origins, ordinary upper delays of 8, 10 and 14 ticks and final lower intervals of 10 and 24 ticks. The [verifier](../research/passive/verify.py) checks complete grids at opening and reset, native passage collision, idle deadlines, entity absence, every lever use, bounds and exact reset. All 368,136 ordered events and per-tick piston power masks agreed with Tickwright. The tests use raw initial states in one orientation. They do not establish survival construction, reach, arbitrary holds, quartz substitution, visibility, disturbance tolerance, reloads or one-input behavior.

In the [deletion sweep](../research/passive/cuts.json) each lever held fixed failed the first opening. All 201 ways to remove two clicks on the same lever while keeping the rest of the schedule fixed failed. Of these, 179 missed opening, 21 missed reset and one left the box. Different schedules or circuitry could still reduce the input count.

## One action per transition

The [single-input screen](../research/passive/one_input.py) keeps one of F, H and K. In place of the other two switches it tries all pairs drawn from air, stone, a redstone block, a lamp, a note block, two types of sculk sensor and four in-plane observer directions. At (5,0) it also tries six choices. This gives 2,178 layouts. With K removed the original support normally loses power. A second set of 22 trials mounts a lit wall torch on stone in that corner in place of K.

The simulator checks a predetermined closed grid after eight settling ticks. A single action starts a 120-tick interval. An exact opening would permit a second interaction and a 120-tick return, for up to three cycles. All trials stopped at setup or opening.

| Stage reached | Count | Outcome |
|---|---:|---|
| Setup mismatch | 1,580 | Excluded before use |
| Opening with F | 10 | At most two aperture cells clear at tick 120 |
| Opening with H | 10 | At most two clear |
| Opening with K | 600 | At most four clear, including unfinished motion |

The [saved results](../research/passive/one_input.json) count empty aperture cells even when the frame or controller is wrong. The best count is a partial observation with a pending update. A full opening requires all nine cells clear and all other checks. The screen fixes the piston geometry, initial states and deadlines. It says little about controllers that relocate pistons or reuse a swept cell.

### Does a longer wait help?

[Java and simulator traces](../evidence/exchange-partial.zip) for four representative failures cover two origins, one lever click per trial, and 240 ticks after a single settling tick. All 45,978 events and power masks agreed. Each row reports the same outcome at both locations. The maximum counts vacant cells at the end of a game tick. A moving piston occupies its cell.

| Lever and substitutions | Peak clear | Tick 120 | Tick 240 | Last write | Idle at tick 240 |
|---|---:|---:|---:|---:|---|
| F, calibrated sensor at H, torch at K | 3 | 2 | 0 | 240 | No |
| H, ordinary sensor at F, torch at K | 2 | 2 | 2 | 45 | Yes |
| K, F removed and calibrated sensor at H | 5 | 4 | 2 | 240 | No |
| K, both upper switches removed | 2 | 2 | 2 | 8 | Yes |

The calibrated sensors had no explicit frequency source. They kept reacting to vibrations during these tests. Neither case with a calibrated sensor was idle at tick 120. The two other layouts stopped changing with seven cells blocked. No trial ever cleared the full aperture or passed the native passage collision test. See the [per-case measurements](../research/passive/partial.json). This is a test of the failed openings only. It establishes neither a closing cycle nor resistance to player movement. The next search should separate a vibration caused by the selected input from those produced by the moving door.

## Reproduce

Use the [pinned tools](../THIRD_PARTY.md) with fresh output paths. The searches check for STOP in their output directories between batches or bounded route searches. To capture Java again, use --archive with an unused archive path in place of --replay.

```sh
cargo build --release --locked --example planar_drive --example control_trace
set -e
python3 -B research/passive/coupled_search.py .runs/coupled-search
cmp .runs/coupled-search/report.json research/passive/coupled_search.json
python3 -B research/passive/reduce_coupled.py .runs/coupled-cuts
cmp .runs/coupled-cuts/cuts.json research/passive/cuts.json
python3 -B research/passive/one_input.py .runs/one
cmp .runs/one/one_input.json research/passive/one_input.json
for mode in edge coupled partial
do
  python3 -B research/passive/verify.py ".runs/replay-$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
  cmp ".runs/replay-$mode/report.json" "research/passive/$mode.json"
done
python3 -B -m unittest discover -s research/passive
```
