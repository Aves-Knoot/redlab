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
