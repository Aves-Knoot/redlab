# Do working 2×3 door halves compose?

**Simulator pilot · 27 December 2026.** One shared lever, counted floor, upright 2×3 aperture. One of the smallest mismatches in this family is a mirrored pair with a slime block at the center of each column. Each side works in isolation. When joined, the halves close but stick together on reopening. Changing one of the two center blocks to honey restores reset. That single edit leaves both half scores unchanged.

## Reproduce the screen

Run in the repository root with a new output directory.

```sh
cargo run --release --locked -j 1 -- paired-comparison .runs/pairs
cargo run --release --locked -j 1 -- validate .runs/pairs/repair.json .runs/pairs/repair-8.json .runs/repair-check --matrix
```

The [frozen output](../research/paired/) uses TickWright `5ad71da4b5449da3605185c91049beb7459fe28a` targeting Java 26.3 on macOS 26.7.5, x86-64 Core i5-8257U, rustc 1.101.0, one worker. The run used the swept-volume scorer from commit `c81f786`. The [implementation](../src/synthesis/comparison.rs) runs headlessly. No game server runs in this command. These are calibration results only. No order-level Minecraft comparison, reload check or record comparison forms part of this pilot.

## What was measured

Each arm has three payload rows, a smooth stone top and one or more sticky pistons covering the payload. The mechanical generator gives 11 arms. The shared roof has 20 direct dust routes with different drops and lever positions. This excludes delayed routes, overhangs, other palettes and other door topologies. A reflected pair uses identical inward-facing arm designs. Its lever and wiring need not be symmetric.

The sweep simulates every arm on each side of every route in isolation, with the opposite payload removed and opposite actuators replaced by inert supports. It then simulates all ordered arm pairs under those routes. Construction uses item placement, 44 warmup ticks and a check of every settled cell, with dust connections learned at warmup. Two cycles follow at an interval of eight game ticks per input change. The full test checks both aperture columns, payload rests, active piston bases and heads at the final two ticks of each phase, plus all 36 cells at each open endpoint. A high half must move **its own material** into all three target cells and clear them on the first cycle, then pass the entire isolated test. This operational threshold avoids calling a partial credit tie a working half.

## Reimplemented scoring rule

[Jogobeny's fitness function](https://github.com/jogobeny/Minecraft-Piston-Door-Optimization-via-Evolutionary-Algorithms/blob/f0d66354d89517cd032a2ed75afb1a5ff957af24/src/pipeline.py#L120-L197) at revision `f0d66354d89517cd032a2ed75afb1a5ff957af24` inspired the exploration signal. The implementation here is independent. The inspected `src/pipeline.py` had SHA-256 `d281ca1b33157ac80a8e90a9f963ad59bc05c1916a1c4d5a39cfeb8432af6a9c`.

For a surviving input, take the maximum score of a three-high column on the outside ring. Each on-state stone earns 1/6, plus 1/6 if air when off. Other occupied cells earn 0.1 each, empty cells zero. Only a full score receives an additional 0.05 times the unused fraction. Input loss gives zero. Here the snapshots are the first close and open endpoints. The input survival check inspects the powered lever in place of the upstream redstone torch. The perimeter wraps the active arm's 2×1 footprint and the bonus uses occupied cells of the complete isolated 6×6×1 fixture. We did not rerun the upstream grid, simulator, population or genetic operators.

`literal` retains the original substring test for `minecraft:stone`. It misses `minecraft:smooth_stone`. `adapted` additionally treats the generator's smooth stone as stone. Slime or honey still earns only 0.1. A functioning isolated smooth stone / adhesive / smooth stone column therefore earns 0.3 literal and 23/30 adapted credit. The search sums the two isolated scores. Only actual paired simulation can count a hit.

## Equal budgets

Each strategy sees the score of a proposed key only after selection. Each key encodes two arm indices and one direct route. Every run gets 128 distinct keys, each charged as two isolated trials plus one assembly. Duplicate proposals are rejected and counted. To make repeated comparisons cheap, the program replays the policies on the common exhaustive measurement table. `unique_isolated` counts distinct side, arm and route lookups in each run. Caching saves different amounts of work for different methods, so the replay timings measure policy and bookkeeping costs only.

- Random draws three independent indices. Local changes one field of its best key, ranked by adapted half credit.
- The crossover methods begin with eight random proposals and keep the best eight, with older ties first. Choose two different elites and cut after either arm. Mutate one field with probability 1/2. LiteralCrossover uses literal credit and Crossover uses adapted credit.
- Archive mutates an elite drawn uniformly from occupied behavior bins. Each bin keeps the highest adapted score. This [GoodAI-inspired](https://github.com/GoodAI/EvocraftEntry/blob/03f778db62ede742b899612171fbd8cbdf45713b/perform_experiment.py#L509-L683) pilot bins the **assembled** first cycle by closed and reopened occupancy masks, last aperture write ticks in each phase and whole-box reset. It gets more feedback than Local. With one lever, there is no second input ordering. Multi-input circuits and Java transfer remain open.
- All stochastic runs use seeds 1 through 8. Random injection occurs every sixteenth index starting at zero and after 16 consecutive rejections. Mechanical takes the exact first 128 keys of the cycle-filtered route-first `synthesize` order once. Its seed zero is a marker for deterministic order. Mechanical prefilters actuator schedules before charging a wired key.

This is a small retrospective pilot on one fixed representation. Runs share the same table and repeatedly encounter the same successful keys. The exercise measures which proposals a method selects within the budget. It cannot estimate each method's speed in an uncached campaign or its probability of finding a novel door.

## Results

Each row sums the runs for that method. Successful runs found at least one complete door. Distinct signatures are counted separately in each run, then summed. Repeats count additional layouts that share an observed signature. A rejected duplicate instead has exactly the same key as a previous proposal.

| Method | Successful runs | Keys | Both halves high | Paired hits | Duplicate proposals | Distinct signatures | Repeats | Replay ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Random | 2/8 | 1,024 | 8 | 2 | 35 | 226 | 798 | 1.648 |
| Local | 7/8 | 1,024 | 42 | 26 | 9,298 | 228 | 796 | 2.043 |
| Crossover | 7/8 | 1,024 | 74 | 35 | 1,110 | 208 | 816 | 1.513 |
| LiteralCrossover | 5/8 | 1,024 | 25 | 11 | 1,086 | 204 | 820 | 1.587 |
| Archive | 7/8 | 1,024 | 24 | 13 | 268 | 234 | 790 | 2.266 |
| Mechanical | 1/1 | 128 | 8 | 8 | 0 | 9 | 119 | 0.305 |

The common measurement sweep took 10.832 seconds. The complete pilot including witness trials took 13.225 seconds. Mechanical found a passing pair immediately and encountered all eight distinct hits within the budget. Adapted crossover found the most hits among the stochastic policies. Local spent the most proposals revisiting its incumbent’s neighbors. Archive reached slightly more behaviors than Local and found half as many hits.

[Summary](../research/paired/summary.json) · [All measurements](../research/paired/table.json) · [Per-run proposals, seeds and costs](../research/paired/runs.json) · [Witness trials](../research/paired/matrix.json)

Of 440 isolated trials, 36 passed. Only 16 had a successful partner on the same route. The maximum literal score admitted 144 pairs. The maximum adapted score admitted 16. Each set contained all eight hits. Even optimal adapted scores cannot distinguish assemblies that jam from those that work.

| Arm relationship | Tested | Both high | Passed together | Survival among high pairs |
|---|---:|---:|---:|---:|
| Reflected | 220 | 8 | 0 | 0% |
| Different | 2,200 | 8 | 8 | 100% |
| All ordered choices | 2,420 | 16 | 8 | 50% |

All candidates were scored against their swept extent. A nonair write outside the operating box fails even if a block returns before the next endpoint. 728 assemblies and 72 isolated trials exceeded the box. The eight passing keys use opposite adhesives with both dust ends stepped down. They contain 28 occupied cells including all supports and the lever. They sweep 6×6×1 and finish aperture writes by game tick 3 on closure and tick 1 on opening, counting the input tick as 1. Endpoint checks continue through tick 8. These are local measurements.

## Minimal paired mismatch

The [left](../research/paired/left.json) and [right](../research/paired/right.json) controls each passed 32/32 trials. The [joined pair](../research/paired/joined.json) passed 0/32. At the first untransformed origin and eight-tick interval, tick 59 left air instead of smooth stone at (1, 1, 0). Three aperture cells remained occupied after reopening. The [one-block repair](../research/paired/repair.json) passed 32/32. All four controls were exercised for 12 cycles each at eight and twelve game ticks, eight orientations and two origins. Occupied extent stayed inside the declared box throughout. Re-importing the saved layouts and protocols through `validate --matrix` reproduced all 128 check counts and first failures.

Each mirrored failure among high pairs ties for fewest occupied cells in this grammar. Every design includes six floor blocks, two three-row arms with two blocks per row, six wire or input cells and at least four roof supports. This gives a lower bound of 28 in this family alone. The repair exchanges the right center slime for honey without changing the wiring, occupied count or swept extent.

To inspect the evidence, pair keys in `table.json` are [left arm, right arm, route]. Isolated keys are [arm, side, route], with left side 0. All indices start at zero. Pair timing fields are zero placeholders for failures. The occupancy masks use bits 0–2 for the left column from bottom to top and 3–5 for the right. Each layout JSON has companion protocols for both input intervals. The layout itself carries no input schedule.
