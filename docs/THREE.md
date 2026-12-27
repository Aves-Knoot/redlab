# Bounded 3×3 door motion

**652 of 8,232 generated layouts closed all nine cells and reset in at most 12 serial piston strokes in a restricted mechanical model.** The search returned two example sequences. Each restored every block and piston on four replays. Neither example has wiring, construction evidence, an authoritative Minecraft test or a seamlessness determination. The historical 56-volume target remains a research reference. See [category evidence](RECORDS.md).

[Configuration](../research/three/sub56.json) · [Complete results and step diagrams](../research/three/results.json) · [Movement and breadth-first search](../research/three/src/motion.rs)

## What fits

The layout generator uses a vertical 3×9×1 lane. It puts one bank of sticky pistons below a three-row aperture and one above. One bank has a single piston stage and one stored row. The other has two stages and two stored rows. Both assignments are searched. In the open state the nine rows consist of three piston levels, three payload levels and three clear levels. Wider or taller boxes leave space around the lane.

| Allowed box | Volume | Lane origin (x,y,z) | Cells outside lane | Space on both sides |
| --- | ---: | --- | ---: | --- |
| 5×11×1 | 55 | (1,1,0) | 28 | Yes |
| 6×9×1 | 54 | (1,0,0) | 27 | Yes |
| 4×13×1 | 52 | (0,2,0) | 25 | No |
| 5×10×1 | 50 | (1,0,0) | 23 | Yes |
| 5×5×2 | 50 | No vertical fit | — | — |
| 7×7×1 | 49 | No vertical fit | — | — |

All six boxes were checked. The four fits reuse the identical local transition graph because nothing outside the lane participates in this model. Additional space may be needed for walls, support, an input, power and updates. A side wall that sticks to the payload could invalidate a sequence. The two exclusions apply only to this nine-high grammar. They say nothing about sideways, offset or multilayer mechanisms. The [earlier endpoint test](SOLVERS.md) used a centered aperture and a bound on net displacement. Here the aperture starts at local row 2 or 4, and the limit applies to total operations.

## Recovered sequences

Coordinates below are relative to the lane origin, starting at zero. Read the diagrams from the top down. The JSON records rows in increasing y order. A dot denotes air, S stone, L slime, H honey, ^ an upward sticky piston and v a downward sticky piston. U and D in the trace denote extended bases and * marks a piston head.

```text
y    fewest pistons    stone floor and ceiling
8         .v.                    v..
7         .v.                    v..
6         SHS                    LLL
5         SHS                    SSS
4         ...                    ...
3         ...                    ...
2         ...                    ...
1         SLS                    SSS
0         .^.                    ^^^
```

- **Three pistons, eight strokes.** Twelve occupied cells when open. All piston actions lie at x=1. Extend at y=0, 8 and 6 to close. Retract at 0, 6 and 8. Extend and retract at 7 to recover both upper rows. The upper front piston itself moves between 7 and 6. Slime and honey meet in the closed doorway.
- **Five pistons, twelve strokes.** Fourteen occupied cells when open. Extend the three lower pistons from left to right, then extend the upper pistons at (0,8) and (0,6). Retract the three lower pistons in the same order, then retract (0,6) and (0,8). Extend and retract (0,7). The exposed floor and ceiling return to stone. The upper row of the closed door contains slime.

The five-piston example is worth testing first because it puts both stages near one side and keeps sticky blocks away from the open passage. A concrete next experiment is to actuate just that upper train through its side, checking for unwanted quasi-connectivity, adhesion and updates at the relocated piston. The lane alone cannot establish that a power path fits.

## Search contract

1. Choose the bank order, one of four single-stage drive masks and one of three double-stage masks. Bit 0 selects x=0, bit 1 selects x=1 and bit 2 selects x=2. Both levels of the double stage use its mask. Choose three rows independently from seven material patterns. This gives 2 × 4 × 3 × 7³ = 8,232 initial layouts without symmetry reduction.
2. From each open layout, breadth-first search settled states in ascending base position order. One action toggles a single sticky piston at its current coordinate. A moving set includes forward obstructions and the rear and lateral movable neighbors of moving slime or honey. Slime and honey do not adhere to each other. An extended base, a head or the active piston cannot be pushed. Reject moves leaving the lane or moving over 12 blocks. Empty extensions and empty retractions are allowed. Exclude blocked pulls, block dropping, short pulses, entities, simultaneous actions and moving-block interactions. All controls are independent abstractions without redstone power, timing or version-specific behavior.
3. Deduplicate by the entire lane and whether the aperture has ever contained nine payload blocks at once. Require an exact return to the original open lane after closure. Keep the shortest full cycle found for each layout. The depth limit counts extensions and retractions separately. A per-layout state cap is reported independently of depth exhaustion.
4. Rank one example by piston count, strokes, adhesive payload count and adhesive count on the open floor and ceiling. Rank a second by the latter surface count, total adhesive payload count, pistons and strokes. Break ties by enumeration order. Replay both full paths four times through the same movement function. The trace records one cycle for each.

Of 701,732 states stored across the separate searches, each included a phase flag. There were 7,580 layouts with no cycle in the stroke budget and zero state-cap interruptions. Twelve successful layouts returned stone along both horizontal edges of the passage. None of the all-stone payloads completed a cycle. These restrictions apply only to the supplied finite grammar. No impossibility claim about vanilla Minecraft follows. The movement rules are an abstract approximation informed by [Tickwright's 26.3 piston resolver](https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/crates/engine/src/blocks/piston.rs). The mechanical stage runs without a redstone simulator. The later power experiment below includes in-process simulation.

## Reproduce

From the project root, use Rust and Cargo as described in the [main guide](../README.md). This isolated package uses only the existing project's dependency families with its own lockfile. The command prints JSON to stdout. The release tests regenerate the entire checked-in result, including each action and diagram, and cover adhesion, collisions, the push limit, an insufficient stroke budget, the state cap and an incomplete reset.

```sh
cd research/three
cargo test --locked --release -j 1
cargo run --locked --release -j 1 -- sub56.json
cargo fmt --check
cargo clippy --locked --release --all-targets -j 1 -- -D warnings
```

On 2026-12-27 UTC the single-threaded release executable on the Intel i5-8257U MacBook Pro took 0.70 seconds wall time, 0.63 user seconds and 2,322,432 bytes maximum resident memory in one `/usr/bin/time -l` run. This measurement includes JSON output and excludes compilation. Other builds were active. Treat it as one short abstract search measurement, separate from full simulation or steady-state throughput.

## Power and update experiment, 2026-12-27 UTC

**Four separate levers drove one generated mechanism through four complete cycles in Java 26.3.** This is a diagnostic rig. A person or test process still has to issue the eight actions in order. There is no automatic controller, built hallway, ordinary single input, survival placement or record result.

The [power report](../research/three/power.json) distinguishes layouts from layout–box pairs. Each of the 652 shortest cycles was replayed mechanically and placed at the four origins above, giving 2,608 pairs. This uses the existing shortest witness for each layout. It does not examine alternative schedules. The [Redstonepedia controls](REDSTONEPEDIA.md) check the grammar's coverage. The 56 and 63 references require five and six horizontal piston bases respectively. Each also starts with three extended bases and a powered lever. The vertical, initially retracted grammar cannot represent either design. Tests pin those mechanical differences. Neither control contributes to these counts.

| Allowed box | Replayed | Direct | Settled | Immediate | Tickwright passes | Tickwright failures |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5×11×1 | 652 | 288 | 144 | 0 | 260 | 28 |
| 6×9×1 | 652 | 272 | 136 | 0 | 272 | 0 |
| 4×13×1 | 652 | 192 | 96 | 0 | 154 | 38 |
| 5×10×1 | 652 | 280 | 136 | 0 | 252 | 28 |
| Total | 2,608 | 1,032 | 512 | 0 | 938 | 94 |

### How the screen works

Assign a distinct lever and a distinct obsidian support to each **actuated position**. A moving piston can be actuated at two positions. Every assigned cell is inside the tested box, in the same plane and empty in every mechanical frame. Planar pairs touch along one face, with the lever attached to its own support. Pairs cannot share cells. The same hardware handles all extensions and retractions, starting from all levers off. A lever is on precisely while its assigned position holds an extended base.

Each stricter screen includes the constraints of those before it. For every source that is on, include both its own cell and its strongly powered support. These conditions model the [lever updates](https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/crates/engine/src/blocks/lever.rs) and [piston power predicate](https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/crates/engine/src/blocks/piston.rs#L244-L255) in a restricted palette.

- **Direct.** A source must reach its assigned base from a neighbor other than the facing side. Forbid direct power to every retracted base after each stroke, including a base that has just been switched off.
- **Settled.** Also forbid quasi-connectivity power to any retracted base in the resulting grid. In one plane this adds the two diagonal cells one block above and the cell two blocks above the receiver.
- **Immediate.** Apply those forbidden-power tests to bases at their old positions just after toggling the lever, before displacement. This rejects even transient exposure of a piston about to move. It excluded all layouts here, including the rig that passed Java tests.

A finite backtracking search exhausts each screen until it finds an assignment or rules out every combination of its allowed pairs. Try the strongest screen first. Replay only the first assignment found per layout and box in pinned Tickwright at (0,100,0), unrotated. Compare one full cycle, six game ticks per stroke. Require the exact scheduled change of extended status on the click tick and no additional change of extended status. Check every cell at the end of each interval, including supports, lever states and empty spaces. The head check requires a sticky head without testing its orientation separately. A queued event alone need not move a base. Unsupported or incomplete traces stop the experiment.

All 512 assignments passing the settled screen passed this Tickwright trial. Another 426 passed despite predicted quasi-power conflicts. The remaining 94 failed. The 1,032 tested assignments produced 222 unexpected base transitions, and 232 assignments queued at least one event at an unexpected address. Counting each original layout once across all four boxes, 336 had a direct assignment, 168 had a settled assignment and 304 passed at least one simulated trial. Failure of one assignment says nothing about other pair choices. One single-worker release run on the same Mac took 5.08 seconds, with 9,375,744 bytes peak resident memory, including the mechanical search, interface enumeration and simulation.

### A counterexample and a hardware test

The report retains a 4×13×1 arrangement where no acceptable lever/support pair reaches (0,8). It also records `failed`, where an unwanted head occupies (2,8,0) at tick 24. The most useful failure is the controlled comparison between `direct` and `swapped`. At (0,0) and (0,1), interchange one lever with its support. Both arrangements expose identical source cells when powered. With the lever below, the rear piston at (1,0) extends first, displacing the front piston before the queued event at (1,1) can extend it. With the lever above, (1,1) extends first and obstructs the rear piston. The first sampled discrepancy is at tick 6. The four-cycle simulator matrix passed all 16 cases for `direct` and failed all 16 for `swapped`. This pair shows why static power screens need an ordered replay. The `failed` sample also failed all 16 cases. The `stone_frame` sample passed all 16 in simulation.

The separate [Java capture](../evidence/three-ports.zip) tests `settled` with these four independent levers. Coordinates are x,y at z=0. Ticks are relative to the start of each 48-tick cycle.

| Lever | Support | Driven base | On tick | Off tick |
|---|---|---|---:|---:|
| (0,0) | (1,0) | (2,0) | 1 | 25 |
| (0,8) | (0,9) | (1,8) | 7 | 31 |
| (0,5) | (0,6) | (1,6) | 13 | 19 |
| (2,7) | (3,7) | (1,7) | 37 | 43 |

In the identity run the doorway closed by tick 15 and the full initial state returned by tick 45. The last two controls operate the same moving piston in different locations. There are 20 occupied cells at rest. The fixture reserves 5×10×1. The identity trial occupied and wrote within x=0…3, y=0…9, z=0. This measures a diagnostic rig, with no claim about the volume of a finished door.

The 16 Java trials covered two locations, four rotations and their mirrors. All 1,600 checks per trial passed in both backends. All 110,272 events per backend matched in order. Simulation runs recorded by `--ports` never start a server. The subsequent server result belongs to this one separate fixture. The next experiment should synthesize the two-phase drive for the moving upper piston from a single input while preserving the reset pulse. Any newly introduced block needs a fresh adhesion and update check.

### Reproduce the interface experiment

From the repository root use a fresh output directory. The package links the same pinned [Tickwright](../THIRD_PARTY.md) engine and trace libraries as the main CLI. No Java process is needed until the last command.

```sh
mkdir -p .runs
cargo run --manifest-path research/three/Cargo.toml --locked --release -j 1 -- \
  research/three/sub56.json --ports .runs/ports
cmp research/three/power.json .runs/ports/power.json
./redlab validate .runs/ports/direct.json .runs/ports/direct.protocol.json .runs/ports-direct --matrix
# Expected to fail at tick 6
./redlab validate .runs/ports/swapped.json .runs/ports/swapped.protocol.json .runs/ports-swapped --matrix
./redlab verify .runs/ports/settled.json .runs/ports/settled.protocol.json .runs/ports-java --matrix
```

## Recover erased wiring in the imported 63 control

**Four delay pairs reproduce the captured piston-power history. Only the original pair reproduces the complete ordered event stream.** This controlled experiment uses Redstonepedia's [satwire-63b-49-49b](../records/redstonepedia/63/source.txt), based on the pockets-63b-50 mechanism. The [manifest](../records/redstonepedia/manifest.json) and [MIT license](../records/redstonepedia/LICENSE) apply. All results count as work on imported designs. No volume or speed improvement is claimed.

The [recovery program](../research/three/recover.py) first replayed the unedited design against the [archived Java control](../evidence/controls.zip). Its initial state, all 103 power frames and all ordered events agreed at the first offset. Then it removed the cell at (4,8,0) from the initial grid. A second experiment erased both (4,8,0) and (5,8,0). In each missing cell the search tested air, smooth stone, a redstone block, or an unlocked repeater facing east or west, delay 1–4, initially powered or unpowered. One fixed configuration had to handle both polarities.

| Erased positions | Assignments | Unchanged setup | Matched every power frame and both endpoints |
| --- | ---: | ---: | ---: |
| (4,8,0) | 19 | 6 | 1 |
| Both | 361 | 99 | 4 |

The procedure used the [control protocol](CONTROLS.md) with a one-tick raw setup. Each candidate ran in Tickwright for one 34-tick cycle with the captured lever flips at ticks 1 and 18. At every tick from rest through tick 34, require equality of the complete list of stationary piston locations and directional power masks. A moving piston omitted from the list differs from an idle unpowered piston. Require an unchanged settled starting grid, nine air cells and 12 matching frame cells at tick 17, then exact whole-grid block-state reset at tick 34. The measured target is the original Java history. Candidate filtering does not use the original states of the removed cells.

The [result](../research/three/recovery.json) recovered the original powered east-facing delay-4 repeater in the one-cell task. Removing both admitted four powered east-facing pairs with delays (1,4), (2,3), (3,2) and (4,1), ordered by increasing x. Each passed the same endpoint and mask checks across three cycles in all 32 original locations. Only (4,1) also reproduced the source's ordered events at all 32. The three alternatives changed intermediate repeater behavior. With (3,1) the first mask disagreement came at tick 8, 23 of 35 frames diverged and the endpoint contract failed. Leaving both positions empty failed at rest.

This finite search compares Rust simulations against Java observations of the original. It performs no new Java run for the edits. The conclusion concerns only this palette, these cells, the archived initialization, positions, orientation and cadence. The successful powered states still require separate construction checks. An exact power match is useful for recovering interfaces, while full order is a stronger test of exact replication.

Run from the repository root with Python 3.12+ and the existing Rust toolchain. The output directory must be fresh. The first capture and hash restoration use local evidence, and the Rust adapter runs a single process per batch. A single-worker run on this Mac took 50.22 seconds wall time including all locations, trace parsing and disk I/O. The output also contains the scores of every tested assignment.

```sh
cargo build --release --locked -j 1 --example control_trace
python3 -B -m unittest discover -s research/three -p test_recover.py
python3 -B research/three/recover.py .runs/restore63
cmp research/three/recovery.json .runs/restore63/recovery.json
```

## Independent Java replay

The follow-up [Minecraft 26.3 experiment](../scripts/check_recovery.py) ran each alternative at all 32 original offsets. Every **edited** layout matched its own simulator prediction for block writes, complete event order, piston power and reset across three cycles per position. Each preserved the original's piston power history and 15/15 stable timing. The intermediate events differ from the original. Matching power masks alone cannot establish trace equivalence.

| East repeater delays by increasing x | Offset checks | Ordered events per backend |
|---|---:|---:|
| [1 and 4](../evidence/recovery/delay-1.zip) | 32/32 | 620,733 |
| [2 and 3](../evidence/recovery/delay-2.zip) | 32/32 | 620,733 |
| [3 and 2](../evidence/recovery/delay-3.zip) | 32/32 | 620,925 |

[Summary](../evidence/recovery/summary.json) · [Original control and protocol](CONTROLS.md). Offline restoration reproduced all 96 comparisons. These are imported variants in one orientation with initialized extended pistons. Placement and reload remain open.

```sh
cargo build --release --locked -j 1 --bin redlab --example control_trace
python3 scripts/check_recovery.py .runs/recovery-audit --replay evidence/recovery
python3 scripts/check_recovery.py .runs/recovery-live
```
