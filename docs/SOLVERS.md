# Solver evaluation for the 3×3 door

This [standalone Rust experiment](../research/solvers/src/main.rs) tests one necessary condition for a restricted door model. It does not affect the search engine or discard candidates. The two solvers share the same distance matrix and use different encodings.

## Question and scope

Can the nine original door blocks occupy nine distinct storage cells when the door is open, if each ends at most **r** cells from its starting position by Manhattan distance?

- Coordinates start at zero. The closed door occupies the 3×3 square at depth zero, with lower corner at `(floor((width − 3)/2), floor((height − 3)/2))`.
- The entire 3×3 opening must be empty through all layers when open. Every other in-box cell is available for storage. All nine blocks persist.
- This is a static geometry problem independent of game version. The distance cap concerns net displacement. It says nothing about elapsed ticks, number of piston operations, or the distance each block actually travels.
- There is no model of movement, access paths, wiring, support, collisions in transit, reset, seamlessness or construction. No block palette, update order or operating sequence is assumed. A satisfying assignment gives a set of possible final cells only.

For each of the six boxes in the brief, the center block is at least two cells from the nearest allowed destination. That alone rules out radius 1 under these assumptions. Larger caps require checking that destinations can be assigned without overlap. No result here establishes a volume bound, rules out a box for a general door, or shows that a working door exists.

## Implementations

| Tool | Formulation and integration | Maintenance and licensing |
| --- | --- | --- |
| [Varisat 0.2.2](https://github.com/jix/varisat) | One Boolean per possible block–cell assignment within radius 3. Each row has exactly one true literal and each column at most one. Assumption literals disable overlong moves per query. The [in-process solver](https://docs.rs/varisat/0.2.2/varisat/solver/struct.Solver.html) is neither Send nor Sync. Create an instance inside each Rust worker if needed. | [Repository metadata](https://api.github.com/repos/jix/varisat) showed the last push in November 2022. Test on each toolchain upgrade. MIT option selected for Varisat and its five companion crates. |
| [Z3 5.5.0](https://github.com/Z3Prover/z3/tree/z3-5.5.0) | Nine distinct integer cell IDs with per-query finite domains. The [Rust bindings](https://github.com/prove-rs/z3.rs) use `z3` 0.25.2 and `z3-sys` 0.14.4. No subprocess or Python call per query. | [Native wheel](https://pypi.org/project/z3-solver/5.5.0.0/) released December 2026. Build a73b5d76aeb833b3e5a7cc4be0d5d4a300994b6c used locally. [Z3](https://github.com/Z3Prover/z3/blob/z3-5.5.0/LICENSE.txt) and both bindings use MIT. |

Both tools run headlessly. Neither simulator behavior nor schematic I/O comes from these solvers. They supply no Minecraft version support, piston behavior, quasi-connectivity, observer timing, zero-tick behavior, directional or coordinate effects, or vanilla conformance tests. A solver failure or unknown result aborts the benchmark instead of counting as unsatisfiable. [Notices](../research/solvers/licenses/) cover the solver libraries and locked Cargo dependencies. No native binaries are included.

## Reproduction

From the repository root, use a Rust toolchain with Cargo, Python 3 with venv and pip, and a native linker. On Intel macOS the script requires macOS 13 or later for the pinned wheel. The script uses one Cargo build job and an isolated virtual environment. It installs a hash-pinned prebuilt Z3 shared library, compiles the Rust bindings and Varisat from source, then runs the release tests and benchmark.

```sh
./research/solvers/probe.sh 50
```

An optional positive repeat count defaults to 10. The script also targets Linux x86-64 but only Intel macOS has been tested. Windows would need separate linker and DLL setup. Pins live in [Cargo.lock](../research/solvers/Cargo.lock) and [requirements.txt](../research/solvers/requirements.txt).

## Measurements

The benchmark uses one warm-up sweep per solver, followed by repeated sweeps. Each sweep builds one fresh solver per box and checks radii 1, 2 and 3 incrementally. Timings include encoding and solver setup but exclude matrix construction, warm-up, compilation and wheel installation. These are repeated geometry queries, with 18 distinct inputs per backend. They do not measure candidate search or simulation throughput.

On 2026-12-27 UTC, both encodings agreed on all 18 checks. Each of 5×11×1, 6×9×1, 4×13×1, 5×10×1, 5×5×2 and 7×7×1 had no matching at radius 1 and a matching at both 2 and 3. The tests also cover an empty storage domain, competition for one destination, and full-depth clearance.

The Intel Core i5-8257U MacBook Pro ran macOS 26.7.5, rustc 1.101.0 and Python 3.14.7. Three runs of 50 sweeps used the release executable under `/usr/bin/time -l`. Each checked 900 queries per solver. Peak resident memory across the combined runs was 36,765,696 bytes. Concurrent builds made timings variable. These short measurements do not establish sustained performance.

| Backend and encoding | Wall seconds per 900 checks, in run order | Median checks/s |
| --- | --- | ---: |
| Varisat Boolean | 0.285658, 0.172373, 0.179817 | 5,005 |
| Z3 integer | 3.425165, 3.247000, 3.607591 | 263 |

**Decision.** This filter cannot distinguish the six boxes at radius 2. Keep it as a solver regression test. Use direct bipartite matching if storage assignment alone becomes a bottleneck. For future bounded movement models, prototype integer constraints in Z3 and compare their answers with a Varisat encoding before trusting pruning. The timings compare two different formulations on tiny inputs, so remeasure on actual transition problems. If cardinality constraints grow, [RustSAT](https://docs.rs/rustsat/latest/rustsat/) offers existing encoders and solver interfaces. It was reviewed only and is not a dependency.
