# Primary simulator evaluation

Use [Tickwright][tw] in-process for Java Edition **26.3**, then verify promising designs against the official server. It offers a version-specific Rust rules table, three schematic formats, controlled player actions, explicit refusals and a trace comparator that checks event order. Preserve absolute origins, rotations and reflections until a device has been tested at each. A match against a saved trace qualifies that fixture only.

## Source pins and integration

Dates below describe the checked-out commits. They do not imply a maintenance commitment.

| Source and revision | Date | License | Headless integration | Data and version scope |
|---|---|---|---|---|
| [httptim/tickwright][tw] · `5ad71da4b5449da3605185c91049beb7459fe28a` | 2026-10-14 | [MIT][twmit] or Apache-2.0 | Rust 2024, `tickwright_engine::run::run` or an interactive `Session`, plus CLI and WASM | [26.3 only][rules], DataVersion 5023. [Schematic library][schem] reads and writes Litematica, Sponge and structure NBT. |
| [Schem-at/Nucleation][nu] · `0454f251749661b679aa2c515d502dea580cdd4d` | 2026-12-26 | [MIT][numit] | Rust `mc_tick::Simulation`, checkpoint/restore, requires explicit setup of block behavior and placement. Prefer the project's [bridge][bridge] or `mc-test` builder if integrated later. | [Trace directory][ntraces] contains 103 JSON captures labeled 26.2 and two labeled 1.21.11. The structure reader also recognizes the 26.3 state encoding. [Full library][nformats] offers Litematica, Sponge and structure I/O. |
| [Ziacud/redstone-sim][rs] · `928ec162c9aec44c1c1eec6a8a991712d6efbac9` | 2026-11-23 | [MIT][rsmit] | JavaScript ESM `World`, direct Node imports. The engine and trace tests run without the viewer or MCP service. A Rust caller would need a bridge or persistent process. | Uses 26.3 Tickwright captures. Litematica read/write, Anvil input and function export. Its [importer documentation][rs] warns that unknown blocks may be omitted. Reject lossy conversions. |

For distributed builds retain upstream notices and license terms. These probes contain no upstream source, Minecraft binaries or captured worlds. The optional adapters below reference local checkouts. Their MIT licenses do not grant rights to redistribute Minecraft.

## Mechanical evidence

| Mechanic | Tickwright | Nucleation | redstone-sim |
|---|---|---|---|
| Sticky piston movement, pull and drop | Push limits 12 and 13, pulse widths 1–3, slime/honey separation and a 2×2 door in [fixtures][quirks] | Moving piston, slime, multi-piston doors, short pulse drop in [mc-tick][mc] | Eight orientations each for pull, one-tick pulse, both limits, slime/honey separation and the door. Piston-displaced item entities excluded in the runner. |
| Quasi-connectivity and zero-tick | Diagonal power, stale QC, regular and sticky zero-tick fixtures | Piston QC and a zero-tick generator in [conformance][nconf] | Eight orientations each for both QC and both zero-tick fixtures |
| Observer timing and update order | Observer chains, clocks, removal during a pulse, observer on sticky piston, update-skipping at reduced caps | Note-block observer, moving observers and competing piston cases. Snapshot comparisons collapse changes within a tick. | Eight orientations each for removal mid-pulse, observer on sticky piston and reduced-cap dust skipping |
| Coordinates and direction | Piston races at distinct origins plus rotations and mirrors | [Tests][nconf] account for world position and placement order. No systematic eight-way replay established here. | Matches both origins and all eight transforms for each dust race |
| Important limits | [Known exceptions][quirks] include orientation randomness for experimental dust, dimension travel, and walls in large update skippers. [Rules][twblocks] recognize waxed copper bulbs, with no unwaxed bulb mapping. | [55-volume example][mc] uses auxiliary entities and belongs to a different category from an entityless door. Version-dependent behavior requires separate qualification. | The [checker][rsconf] skips unsupported stimuli including player placement. It shares captures and references some Tickwright item logic, limiting independence. |

**Observed counterexample to translation symmetry.** In the committed 26.3 traces, replaying the final block writes of `dust_piston_race_a@r0` at (0, 100, 0) leaves the east-facing piston extended. The same layout in `dust_piston_race_b@r0` at (37, 100, −21) leaves the north-facing piston extended instead. Six of the eight transforms switch winners across these origins. Keep the position in the evaluation cache key. See the [paired fixtures][races] and [captures][captures].

**Verification boundary.** [Tickwright's capture driver][capture] clears a temporary world, sets clear weather, places initial states with quiet flags and executes stimuli before each tick. Entity-enabled fixtures can change RNG, spawning and random ticks. Keep entities and experimental flags off for ordinary entityless builds. Check normal placement and repeatable inputs separately. Quiet placement can seed a transient state a player could never build. Use a fresh scratch universe, since the driver deletes it recursively. Compare version, fixture identifier, origin and duration before comparing the events. A timeout, unsupported mechanism or incomplete trace cannot certify a design.

## Measurements on Intel macOS

MacBook Pro, Core i5-8257U, 16 GB, Darwin 25.6.0 x86-64. Rust 1.101.0 and Node 24.24.0. Other development builds were active. Results are short wall-clock baselines under contention, with no thermal stabilization. They exclude search, scoring, candidate deduplication, real-server time and schematic parsing.

**Tickwright.** All 112 tests passed across the engine, materials, schematic and trace crates, with no ignored tests. The release build and tests took 473.64 seconds in total. The [conformance test][twconf] took 97.15 seconds including fixture loading, decompression, simulation and comparison. The test can tolerate mismatches for fixture families absent from [its requirements][expected], so the [capture audit](probes/captures.py) checks the names independently. All **2,239 existing captures across 270 families** required strict order matching at this revision. These are replays of saved Minecraft data. A newly generated candidate still needs its own server run.

**redstone-sim.** The full replay processed 2,239 saved captures in 136.27 seconds including gzip decoding, unsupported cases and comparison, with peak RSS 571,125,760 bytes. It matched state and phase for 1,496, crashed on zero and classified 743 as unsupported. Of these, 452 involved non-item entities and 48 required block placement. The CLI also reports 1,496 order successes, but [its checker][rsconf] returns success without testing order for 112 experimental captures. That leaves **1,384 actual order checks**. Container event checking was off. All 43 tests in the seven selected engine and replay files passed. The MCP service and web viewer were outside this test.

**Nucleation.** Built the release versions of `mc-tick` and `mc-tick-trace` with an [isolated manifest](probes/nucleation.toml) and ran the upstream [conformance test][nconf] unchanged. Its default run passed 79 tests, with two ignored. The warm test binary took 1.06 seconds and the command used 23,130,112 bytes peak RSS. Running both ignored tests explicitly yielded one further pass and **one reproducible divergence**. The 6×6 door completed its cycle. In the [slime extender case][slime], the 26.2 capture shows a moving sticky piston at (1, 1, 1) at the end of tick 5. The simulator instead leaves a stationary extended sticky piston there. Keep that mechanism out of the trusted set. The last command below deliberately reproduces this failed test.

**Fixed-input trace throughput.** Each cell shows the median and full range in runs per second over five batches after 32 warm-up runs. Each run creates a fresh simulated world and processes the same orientation and stimuli. The event counts refer to Tickwright and redstone-sim. Nucleation only recorded block writes during its timed runs.

| Fixture | Game ticks | Events | Tickwright | redstone-sim | Nucleation |
|---|---:|---:|---:|---:|---:|
| `lever_lamp` | 12 | 67 | 3,595.3 (1,265.1–4,826.6) | 2,568.4 (557.7–5,778.8) | 12,829.3 (9,521.6–13,157.5) |
| `sticky_piston_pull` | 16 | 211 | 2,383.3 (1,664.4–3,023.1) | 444.4 (319.5–1,048.7) | 8,955.4 (8,619.0–9,575.9) |
| `piston_door_2x2` | 30 | 750 | 1,245.6 (626.1–1,327.0) | 104.3 (78.9–136.8) | 4,585.9 (3,333.4–5,094.5) |

The [Rust probe](probes/tickwright.rs) reuses a resolved fixture and records each trace, 1,024 runs per batch. Peak RSS was 5,558,272 bytes. The [Node probe](probes/redstone-sim.mjs) invokes the upstream replay function 128 times per batch. It also transforms a cached fixture, validates initial state, snapshots blocks each tick and normalizes events. Peak RSS was 92,876,800 bytes.

The [Nucleation probe](probes/nucleation.rs) replayed the same three unrotated Java 26.3 captures and matched every end-of-tick block state before timing. It rebuilt the world and registered behavior for each run, recording 4, 13 and 48 writes respectively, 1,024 runs per batch. Peak RSS was 4,055,040 bytes. It did not compare event order. These timing differences and the changing background load prevent direct engine speedup claims. The door has two inputs and is useful as a workload only.

## Repeat the measurements

Use fresh, disposable checkouts. The commands assume Bash on macOS with Rust, Node 20+, Python 3 and Git. Set `PROBES` from this repository root, then change to an empty scratch directory. The exact source revisions above are required to reuse the same captures.

```bash
PROBES="$PWD/docs/probes"
cd "$(mktemp -d)"
fetch_pin() {
  git init -q "$2" &&
  git -C "$2" fetch --depth 1 "https://github.com/$1.git" "$3" &&
  git -C "$2" checkout -q --detach FETCH_HEAD
}
fetch_pin httptim/tickwright tickwright 5ad71da4b5449da3605185c91049beb7459fe28a
fetch_pin Ziacud/redstone-sim redstone-sim 928ec162c9aec44c1c1eec6a8a991712d6efbac9
fetch_pin Schem-at/Nucleation Nucleation 0454f251749661b679aa2c515d502dea580cdd4d
(
  cd tickwright
  cargo test --release --locked -j2 -p tickwright-engine -p tickwright-trace \
      -p tickwright-schematic -p tickwright-materials -- --nocapture
  cp "$PROBES/tickwright.rs" crates/engine/examples/fixture_bench.rs
  cargo build --release --locked -j1 -p tickwright-engine --example fixture_bench
  /usr/bin/time -l target/release/examples/fixture_bench
)
(
  cd redstone-sim
  mkdir -p vendor
  ln -s ../../tickwright vendor/tickwright
  /usr/bin/time -l node conformance/run.js --level order --json ../rs-results.json
  node --test --test-concurrency=1 test/{vanilla,conformance,rewind,containers,sculk,crafting,small}.test.js
  /usr/bin/time -l node "$PROBES/redstone-sim.mjs"
)
python3 "$PROBES/captures.py"
(
  mkdir oracle-probe
  cd oracle-probe
  cp "$PROBES/nucleation.toml" Cargo.toml
  mkdir src
  cp "$PROBES/nucleation.rs" src/main.rs
  cp ../Nucleation/Cargo.lock .
  ln -s ../Nucleation/crates/mc-tick/tests tests
  cargo fetch --target x86_64-apple-darwin
  cargo build --locked --release -j1
  /usr/bin/time -l target/release/oracle-probe
  cargo test --release --locked -j1 --test conformance -- --test-threads=1
  /usr/bin/time -l cargo test --release --locked -j1 --test conformance -- --test-threads=1
  cargo test --release --locked -j1 --test conformance -- --ignored --test-threads=1
)
```

[tw]: https://github.com/httptim/tickwright/tree/5ad71da4b5449da3605185c91049beb7459fe28a
[twconf]: https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/crates/engine/tests/conformance.rs
[expected]: https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/crates/engine/tests/expected.txt
[twmit]: https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/LICENSE-MIT
[rules]: https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/crates/engine/src/rules/mod.rs
[twblocks]: https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/crates/engine/src/rules/v26_3.rs
[schem]: https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/crates/schematic/src/lib.rs
[quirks]: https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/fixtures/QUIRKS.md
[capture]: https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/harness/src/tickwright/harness/Capture.java
[races]: https://github.com/httptim/tickwright/tree/5ad71da4b5449da3605185c91049beb7459fe28a/fixtures/phase2
[captures]: https://github.com/httptim/tickwright/tree/5ad71da4b5449da3605185c91049beb7459fe28a/traces/26.3
[nu]: https://github.com/Schem-at/Nucleation/tree/0454f251749661b679aa2c515d502dea580cdd4d
[numit]: https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/LICENSE
[mc]: https://github.com/Schem-at/Nucleation/tree/0454f251749661b679aa2c515d502dea580cdd4d/crates/mc-tick
[bridge]: https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/crates/nucleation/src/bridge/mc_tick.rs
[ntraces]: https://github.com/Schem-at/Nucleation/tree/0454f251749661b679aa2c515d502dea580cdd4d/crates/mc-tick/tests/traces
[slime]: https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/crates/mc-tick/tests/conformance.rs#L2015-L2031
[nconf]: https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/crates/mc-tick/tests/conformance.rs
[nformats]: https://github.com/Schem-at/Nucleation/tree/0454f251749661b679aa2c515d502dea580cdd4d/crates/nucleation/src/formats
[rs]: https://github.com/Ziacud/redstone-sim/tree/928ec162c9aec44c1c1eec6a8a991712d6efbac9
[rsmit]: https://github.com/Ziacud/redstone-sim/blob/928ec162c9aec44c1c1eec6a8a991712d6efbac9/LICENSE
[rsconf]: https://github.com/Ziacud/redstone-sim/blob/928ec162c9aec44c1c1eec6a8a991712d6efbac9/conformance/run.js
