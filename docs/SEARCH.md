# Search dependencies and fixture selection

Use the [Nucleation changeover switch](../fixtures/nucleation/README.md) for the first reversible mechanical test. It has a single binary input, two independent output wires and one block that must return to its starting position after each cycle. Its embedded assertions provide a test target, with the official server as the independent check. This fixture is a reproduction. Keep it separate from later generated discoveries.

## Secondary projects

Dates below are commit dates for the evaluated snapshots. Mechanical support describes the inspected implementation. None of these projects establishes actual Minecraft behavior by itself.

| Property | [redstone-rs, Oct 18 2026](https://github.com/azazo1/redstone-rs/tree/8984ca59ea2d42e7cd875f2506369ca8e16ecd60) | [MCHPRS, Dec 16 2026](https://github.com/MCHPR/MCHPRS/tree/3c93c33066e1e3da568235d9002f2c816384e6e8) | [MinecraftHDL, Nov 25 2020](https://github.com/itsfrank/MinecraftHDL/tree/c66690ae2f1ee2b04aae214a694eb6fe0e03d326) |
|---|---|---|---|
| Version and execution | Java 26.1.2. Embedded Rust library and headless CLI | Java 1.20.4 subset. Rust world, event handlers and Redpiler graph compiler run headless | Forge 1.10.2 generation from Yosys JSON. Standalone Java graph parser |
| Movement and quasi-connectivity | [Piston rules](https://github.com/azazo1/redstone-rs/blob/8984ca59ea2d42e7cd875f2506369ca8e16ecd60/crates/redstone-java-26/src/rules/piston.rs) check quasi-power, sticky movement, branches and push limit | No piston movement or quasi-power path found in the [simulation crate](https://github.com/MCHPR/MCHPRS/tree/3c93c33066e1e3da568235d9002f2c816384e6e8/crates/redstone/src) | No simulator. Combinational synthesis only |
| Observer and zero-tick | [Observer and moved observer tests](https://github.com/azazo1/redstone-rs/blob/8984ca59ea2d42e7cd875f2506369ca8e16ecd60/crates/redstone-java-26/tests/components.rs). Special retraction event for a still-extending block. Short-pulse parity unproven | Wire connectivity recognizes observers. No active observer timing or zero-tick piston handling found | Neither behavior modeled |
| Direction and location | Orientation-aware code and transformed imports. Coordinate-sensitive parity unproven | Directional components. Changes in update order or location require independent checks | Placement and routing only |
| Formats | [Litematic, vanilla structure and Sponge I/O](https://github.com/azazo1/redstone-rs/tree/8984ca59ea2d42e7cd875f2506369ca8e16ecd60/crates/redstone-io/src/structure) | [Sponge v2/v3 read, v2 write](https://github.com/MCHPR/MCHPRS/blob/3c93c33066e1e3da568235d9002f2c816384e6e8/crates/schematic/src/lib.rs) | Verilog and Yosys netlists. No standalone schematic round trip found |
| Evidence against Minecraft | [External Java oracle protocol](https://github.com/azazo1/redstone-rs/tree/8984ca59ea2d42e7cd875f2506369ca8e16ecd60/tools/vanilla-oracle). Our Rust checks use no JVM | Upstream [tests](https://github.com/MCHPR/MCHPRS/tree/3c93c33066e1e3da568235d9002f2c816384e6e8/tests) compare expected states across in-project backends | Example designs and screenshots. No automated vanilla comparison located |
| Licensing and recommendation | [Manifest](https://github.com/azazo1/redstone-rs/blob/8984ca59ea2d42e7cd875f2506369ca8e16ecd60/Cargo.toml) declares MIT, no standalone license notice found. Clarify notice and generated game-data terms before redistribution. Candidate for a second opinion on 26.1.2 only | [MIT](https://github.com/MCHPR/MCHPRS/blob/3c93c33066e1e3da568235d9002f2c816384e6e8/LICENSE). Consider only for static wiring with repeated inputs. Recompilation cost matters when mutating topology | No project license found. No code integrated. [Limitations](https://github.com/itsfrank/MinecraftHDL/blob/c66690ae2f1ee2b04aae214a694eb6fe0e03d326/README.md) preclude sequential control |

## Local measurements

Intel i5-8257U, 16 GB, Intel macOS, Rust 1.101.0, Temurin 25.0.5.1. Concurrent builds on this machine make short timings noisy. These tests exercise different operations, so their rates cannot rank the engines or predict search throughput.

**MinecraftHDL** — Built the Java graph importer without Forge and ran [GraphCheck](probes/GraphCheck.java) on its three-input AND sample. All 4,000 imports produced six vertices and five directed edges. The first 1,000 took 3,660 ms and the next three batches took 1,783, 1,259 and 1,570 ms respectively. Peak JVM RSS was 233,947,136 bytes. An independent rerun of the saved recipe passed again, with 3,410, 1,294, 1,003 and 954 ms per batch. This includes JSON file I/O and graph construction. It omits synthesis, placement and simulation. The full mod requires a separate legacy Forge development tree and has no build wrapper in this snapshot.

[Reproduction commands](probes/README.md) include the version-specific report generation step. A clean checkout of redstone-rs initially failed in its build script because the 1,506 per-item component files were missing. The [official 26.1.2 server bundle](https://piston-meta.mojang.com/v1/packages/b0004e16ba0789e3e8ef109a2f3808ca200b3c31/26.1.2.json) generated those reports locally. This operation only extracts data and supplies no behavioral evidence. The engine under test and the main project's 26.3 GameTest harness target different versions.

**MCHPRS** — Building the redstone and schematic packages succeeded but their unit-test targets ran zero assertions. The separate headless runner exercised all 33 upstream component tests and 9 timing tests across the event engine and two Redpiler settings. All passed. A [replay probe](probes/repeat.rs) ran the upstream T flip-flop test, which rebuilds the world, toggles its lever five times and checks 26 redstone ticks. Using test optimization level 1 after ten warm-ups, three batches of 100 took the following times. The compiled columns include graph construction on every replay.

| Batch | Event engine, ms | Direct compiler, ms | Optimized compiler, ms |
|---|---:|---:|---:|
| 1 | 36.66 | 37.77 | 48.78 |
| 2 | 36.71 | 30.16 | 38.65 |
| 3 | 39.27 | 134.63 | 35.41 |

The outlier and similar medians provide little reason to use compilation for this tiny rebuilding workload. Long runs of an unchanged circuit would require a separate experiment.

**redstone-rs** — The Java 26 rules suite passed 115 tests in 7.48 s with six expensive upstream diagnostics ignored by default, including the 3×3 gate comparison. The [strict auto-mode probe](probes/switch_eval.rs) loaded the unmodified switch with offset correction. It checked both final wire powers after each of 800 lever changes, passing 400 cycles. The first two transitions showed both wires unpowered at ticks 1 and 2 and the destination wire at power 15 from tick 3. In an unoptimized test build the four batches of 2,000 game ticks took 143.2, 137.4, 130.3 and 122.0 ms. The median after the first batch was 15,352 game ticks/s. This excludes loading and world creation, includes reading both wires every tick, and exercises one fixed world.

## Options after vanilla verification

Keep the first experiments simple. Give random selection and single-edit hill climbing the same seeds, candidate grammar and evaluation budget. Count duplicate proposals, unsupported trials, functional solutions, and time to first validated design separately. Compare the number of unique evaluations as well as elapsed time. Keep parser or input failures out of the fitness function. Retain both initial and final constructions so a saved design can be verified from scratch.

The following are research options reviewed through their documentation, with no dependencies added.

- [genetic_algorithm 0.28.0](https://docs.rs/genetic_algorithm/0.28.0/genetic_algorithm/) (MIT or Apache-2.0) supports discrete genotypes and both hill climbing and evolution in Rust. Test whether its gene-level operators can preserve component support and input placement before adopting it.
- [symbios-genetics 0.2.3](https://docs.rs/symbios-genetics/0.2.3/symbios_genetics/) (MIT) provides MAP-Elites, novelty search and serializable evolution. A small grid indexed by observed displacement and reset latency could preserve distinct intermediate behaviors. A populated cell does not imply validity.
- [genetic_algorithms 3.1.0](https://docs.rs/genetic_algorithms/3.1.0/genetic_algorithms/) (Apache-2.0) offers tree genetic programming. Evaluate it only for control-expression synthesis if a discrete timing problem survives simpler baselines.
- [pyribs](https://github.com/icaros-usc/pyribs) provides an independent quality-diversity reference for batched offline experiments. Keep simulation in Rust.
