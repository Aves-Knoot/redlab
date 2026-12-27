# Measurement log

Intel i5-8257U MacBook Pro, 16 GB RAM, x86-64 Darwin 25.6.0, Rust 1.101.0 release build. All figures are development measurements under concurrent builds. No sustained thermal run has been performed.

| Workload | Timing | What it measures |
|---|---|---|
| Nucleation changeover switch, 500 repetitions | 1.160 s, 431/s, 10,182,656 bytes process peak RSS | Single thread, 80 game ticks per trial. Rebuild simulation state, record events, score 40 samples. Reuses one resolved construction after warmup. Excludes schematic decoding, search and Java. |
| [Solver probes](docs/SOLVERS.md) | 5,005/s Varisat, 263/s Z3 | Repeated small static storage checks. No redstone simulation. |

Run `/usr/bin/time -l ./target/release/redlab bench fixtures/nucleation/piston_switch.schem fixtures/switch.json 500` after building. On macOS, read maximum resident set size in bytes. The simulation rate does not measure unique candidate throughput.
