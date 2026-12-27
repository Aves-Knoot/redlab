# Measurement log

Intel i5-8257U MacBook Pro, 16 GB RAM, x86-64 Darwin 25.6.0, Rust 1.101.0 release build. All figures are development measurements under concurrent builds. No sustained thermal run has been performed.

| Workload | Timing | What it measures |
|---|---|---|
| Nucleation changeover switch, 500 repetitions | 1.160 s, 431/s, 10,182,656 bytes process peak RSS | Single thread, 80 game ticks per trial. Rebuild simulation state, record events, score 40 samples. Reuses one resolved construction after warmup. Excludes schematic decoding, search and Java. |
| [Solver probes](docs/SOLVERS.md) | 5,005/s Varisat, 263/s Z3 | Repeated small static storage checks. No redstone simulation. |

Run `/usr/bin/time -l ./target/release/redlab bench fixtures/nucleation/piston_switch.schem fixtures/switch.json 500` after building. On macOS, read maximum resident set size in bytes. The simulation rate does not measure unique candidate throughput.

## Generated extender campaign

The fixed seed in [extender.json](examples/extender.json) covered 2,952 distinct parameter combinations, including all four directions. The two-worker run evaluated the complete space in 2.33 seconds inside the batch loop. Wall time including startup and export was 2.51 seconds, or about 1,176 combinations/s. Peak process RSS was 7,688,192 bytes. All evaluations used fresh item placement, 8 setup ticks and 3 cycles at 8 ticks per half-cycle. 492 passed the simulation checks. The 12-cycle Java matrix was a separate run and is excluded from those rates.

A single worker, changed batch size and a restart after 1,500 trials yielded identical 492 ranked hits and byte-identical winning Sponge file. Combined batch time was 4.03 seconds. These are short, loaded-machine results. Different devices and longer cycles can cost much more.

## 2×2 door optimization

All 192 layouts were evaluated in 1.056 s in the final development run with explicit wire directions. Of those, 120 passed three cycles. The cheapest valid member had volume 30 and 24 blocks. See [raw results](discoveries/door-2x2/comparison.json).

| Policy | Replays hitting both minima in 12 new evaluations | Mean best volume |
|---|---:|---:|
| Seeded random without replacement | 12 of 32 | 31.41 |
| Greedy single-field mutation | 0 of 32 | 35.31 |
| Volume then block count | 0 of 32 | 40.00 |
| Prefer wiring that spans both piston columns, then size | 32 of 32 | 30.00 |

All four policies start with the same working layout. Local search samples unevaluated neighbors of the incumbent until exhausted and then falls back to random. Trials use identical seeded shuffles. Ranking solely by size wasted every query on disconnected designs. The wiring preference was added after observing this failure and tuned on this family. Its priority can be wrong for other mechanisms. These replays measure queries from the deterministic simulation table, not throughput or generalization. The benchmark includes no public record comparison.

## Paired synthesis

The [2×3 search](discoveries/paired-2x3/summary.json) enumerated 121 arm pairs, retained 15 mechanical cycles and screened 128 distinct wiring combinations in 0.731 seconds, about 175 candidate screens per second. Eight passed the initial two-cycle screen. Timing includes mechanical generation and excludes finalist replay, exports and Minecraft. The corresponding 2×2 and 2×4 configurations produced 26 and four first-stage passes, respectively, in 128 trials each. Their finalists passed both simulator matrices. The [2×2 finalist](discoveries/paired-2x2/README.md) subsequently passed both server matrices. The 2×4 finalist still requires server verification. These runs were deterministic and bounded. Counts describe the sampled prefixes, not the total number of working doors.

## Multi-target experiments

The [campaign comparison](docs/CAMPAIGNS.md) on the Intel Mac used release builds and included candidate generation, structural rejection, screening, interprocess communication and SQLite checkpoints. Guided evaluated 16,000 distinct proposals in 22.03 seconds (726/s) and randomized took 25.09 seconds (638/s). Structural rejections alone accounted for 7,489 and 6,828 proposals. These rates mix targets and cheap failures. The single-worker 3×3 edit sweep averaged 485 distinct screens/s for 76,555 candidates. Each screen can fail during setup. No sustained thermal stability claim follows.

The separate 256-query promotion run spent 81 seconds including two live Java matrices. Its periodic CPU and memory fields cover only the controller and evaluator processes. Server costs are excluded from those fields. Concurrent development, restart tests and server work varied across runs.

### Downward double piston extender

The [folded route study](docs/EXTENDERS.md) generated 440 layouts and tested two cycles each in 1.302 seconds in the release build on the Intel Mac. This includes 200 layouts with failed placements. Of the 240 remaining layouts, 22 passed. Timing excludes the finalist matrix and server startup. The [raw run](discoveries/down-double/summary.json) records the selection criteria and elapsed time. A separate replay of both Java archives validated 789,456 ordered events.

### Worker scaling and independent 3×3 search

[Six timed batches](docs/PERFORMANCE.md) evaluated the same 1,536 imported-control edits with one, four and eight workers. Eight workers achieved 4.26 times the aggregate single-worker rate with identical results. The [separate placed 3×3 study](docs/THREE_GENERATOR.md) evaluated 384 mechanism and timing combinations in 9.11 seconds under concurrent load. These are different simulation workloads.

### Single-input relay and planar timing

Four workers tested 256 [relay settings](docs/RELAY.md) in 3.86 seconds, including export of the reference. Four passed two constructed cycles in simulation. No cases were unsupported. The two 16-case Java matrices for the enclosed build took 252.9 seconds combined with one JVM at a time, a 2 GiB heap limit and two active processors. The [separate planar sweep](docs/PLANAR3.md) screened 5,376 programmed timing choices. Its 72 passes use forced signals and have no complete-build success rate.

### Passive pulse search

The [bounded routes](research/passive/routes.json) explored 5,500 simulated transitions from 395 dequeued states. Paths were replayed from the original closed state. The timing sweep independently evaluated 1,680 settings across three cycles with early rejection. It matched 90, missed an expected state in 1,508 and rejected 82 for motion beyond 7×7. These trials still used three software outputs. The physical rigs use separate levers behind the mechanism. Their [server counts and limitations](docs/PASSIVE.md) are separate from the timing sweep.
