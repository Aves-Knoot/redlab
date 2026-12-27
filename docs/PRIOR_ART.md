# Who has already automated redstone discovery?

Reviewed 2026-12-27 UTC. This research informs [the working goals](../GOAL_UPDATES.md), [solver evaluation](SOLVERS.md), [search experiments](SEARCH.md) and [record checks](RECORDS.md).

**Yes, independent teams have automated important parts of the same problem.** Redstonepedia is the closest match. Its agents found a 56-volume 3×3 and its SAT work reconstructed wiring on a separate 63-volume mechanism. The research opportunity is to reproduce the controls, improve search for smaller mechanisms that admit wiring, and test them under the exact category rules. The reviewed evidence does not establish a smaller, independently reproduced winner for the requested category.

Here, *reported* means the author describes the result. *Recounted* means we checked the deposited files and recomputed counts. Neither means this review rebuilt the circuit in vanilla. The project’s own Java evidence belongs in the project test logs. GitHub links use inspected revisions. License labels describe the reviewed projects. Code, external assets and Minecraft distributions can have different terms.

## 1. Use Redstonepedia as the first engineering reference

[Redstonepedia](https://github.com/vjeux/redstonepedia/tree/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a) by Christopher Chedeau ([MIT](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/LICENSE)) runs Minecraft Java 26.3 server classes in isolated levels inside a JVM. It exposes tick stepping, a verifier, parallel searches and [agent notebooks](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/tracks/README.md). Start with the small text designs and the [judge](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/crates/piston-door/src/lib.rs). Benchmark the sandbox on the same machine and fixtures before deciding whether to adopt it as an accelerator. Preserve independent vanilla validation. An upstream performance claim gives no local throughput measurement.

The README describes an earlier 80-volume design. The [later archived leaderboard](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/LEADERBOARD.md) and actual designs give stronger controls. File suffixes count placed blocks. In the table, opening and closing use the upstream worst cycle at the first position, in game ticks.

| Reference and provenance | Volume | Placed | Open / close | What to test |
|---|---:|---:|---:|---|
| [e78k-h5](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/archive/e78k-h5-41b.txt), iterative agent refinement | 56 (7×8×1) | 41 | 36 / 19 | State import, initially powered lever, extended piston and head, observer and dropper interactions |
| [satwire-63b-49](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/archive/satwire-63b-49-49b.txt), existing mechanism rewired with SAT | 63 (7×9×1) | 49 | 15 / 15 | Recover a known wiring solution, then compare timing and volume tradeoffs |

SHA-256 of the upstream text files in row order, before any conversion

```text
fa38d9e806fb85166d44673f247f49c6360373af8e6989d4b7b3b18799926a51  e78k-h5-41b.txt
ac04b579203d7d17749b20ea36b652fc17633bdf4d63a8504e5d680240aabf99  satwire-63b-49-49b.txt
```

**Why these controls matter.** The 56 is a separate agent entry from the historical human 56 in [the register](RECORDS.md). The [upstream rules](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/docs/rules.md) score the swept box excluding the lever. They include a full 12-cell frame test when open, allow intermediate bounce, and prescribe three cycles at 32 positions for records. They initialize by raw placement, shaping wire and updating each block before settling. Check natural construction, reloads, mirrors, timing dependence and the exact community hallway rule separately. Resolve any difference before comparing results. A project leaderboard is insufficient evidence for the current community record.

**Reuse the solver’s method.** [satwire.rs](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/crates/piston-door/src/satwire.rs) and its [experiment log](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/tracks/satwire/NOTES.md) describe a flat mechanism with prescribed piston power each tick. The solver assigns one state to each free cell, sharing one layout between the open and close traces. RustSAT and CaDiCaL propose placements. The game rejects failures and the solver excludes those placements. A level-sensitive model can miss quasi-powered pistons waiting for a neighbor update. The log also identifies approximated repeater races and missing torch burnout. First score the known wiring against the encoded model and save mismatch ticks. Keep a separate label for an impossible prescribed power trace, an exhausted palette and a timeout. A different firing order can still work.

Their [whole-box experiment](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/tracks/boxproof/NOTES.md) also searches over block types and both traces within a finite time bound. It distinguishes restricted race handling and witness search. Use its fixed-cell and partially freed cases to evaluate our movement model before attempting unrestricted search. Neither approach rules out all smaller doors.

## 2. Separate LLM design, automated tuning and game verification

### Piston Door Bench

[amilcodes/mc-evals](https://github.com/amilcodes/mc-evals/tree/126b4e6694b73b90437d474d3751b1de6fa9be9b) reports 54 valid runs out of 64 completed, with a best standard 3×3 seamless volume of 70 and a 4×4 of 240. Its [grader](https://github.com/amilcodes/mc-evals/blob/126b4e6694b73b90437d474d3751b1de6fa9be9b/grader/pdgrader/grade.py) steps a Java 26.3 server. It records both doorway arrival and the last block change. The benchmark also runs deliberately changed game timings. Keep those experiments in a separate group. No project license was identified at this revision, so use the published results and implement comparisons independently.

**Recounted timing results.** The [speed log](https://github.com/amilcodes/mc-evals/blob/126b4e6694b73b90437d474d3751b1de6fa9be9b/runs/bench/search_pilot/speed_census.jsonl) contains 54 rows. Group by whether `physics` is empty. A gain requires a valid `confirm.final`, equal volume and lower opening plus closing time than `base`. The final column additionally requires 11 placements and a valid 180° turn.

| Physics | Rows | Gains | Gains passing those robustness checks |
|---|---:|---:|---:|
| Standard | 42 | 26 | 25 |
| Changed | 12 | 9 | 9 |
| Total | 54 | 35 | 34 |

The exception `w3-sonnet-c` passed seven placements and failed rotation. The published [search procedure](https://github.com/amilcodes/mc-evals/blob/126b4e6694b73b90437d474d3751b1de6fa9be9b/runs/bench/search_pilot/SPEED.md) tries up to three greedy rounds. In `w1-fable-a`, changing a west-facing delay-four repeater to a west-facing observer took 34/22 ticks to 28/16 at volume 70. This gives a concrete edit to try on our own mechanisms.

**Recounted size results.** The [3×3 log](https://github.com/amilcodes/mc-evals/blob/126b4e6694b73b90437d474d3751b1de6fa9be9b/runs/bench/search_pilot/census_w1-fable-a.jsonl) has 3,416 distinct position and replacement pairs with 815 final passes. The [4×4 log](https://github.com/amilcodes/mc-evals/blob/126b4e6694b73b90437d474d3751b1de6fa9be9b/runs/bench/search_pilot/census_w4-4x4-opus-e.jsonl) has 8,960 with 2,288 final passes. Counting rows with `final.valid` true gives zero successful deletions and minimum resulting volumes of 70 and 240. These are local results under the [tested palette and exclusions](https://github.com/amilcodes/mc-evals/blob/126b4e6694b73b90437d474d3751b1de6fa9be9b/runs/bench/search_pilot/CENSUS.md). A coordinated rewiring can still shrink a design.

### PistonBench

[PistonBench](https://pistonbench.ayush.digital/) reports four-hour door and bridge tasks. The [published summary](https://pistonbench.ayush.digital/summary.json) had 54 model/task combinations across nine tasks and six model configurations. Summing attempt IDs gives 270 attempts and summing pass counts gives 136. These are benchmark outcomes, separate from the number of internal simulator evaluations.

**The 4.5 million and 16 figures are an author report.** [Ayush Paul’s launch post](https://x.com/hyusapx/status/2135097738106945586) ([readable thread](https://nitter.cf/hyusapx/status/2135097544133013723)) says Opus tried about 4.5 million firing sequences in a custom simulator and found 16 theoretical solutions. It failed to wire them and submitted a static wall. The public summary does not allow a recount of those sequences. Record these as theoretical candidates only. The [same thread](https://x.com/hyusapx/status/2135097775079743799) reports a quartz-door test that missed occlusion. Test front and rear clearance explicitly. The reviewed pages did not establish a reusable solver license or an exact server build.

### Redstone Bench

[Adam Holter’s site](https://redstone-bench.adamholter.chatgpt.site/) and [MIT repository](https://github.com/adamholter/redstone-bench/tree/127b8efd4e3b9c60d4312435ab3f3da64de26b77) provide 16 tasks spanning doors, extenders, logic, memory and timing on Java 26.3. The standard budget is 40 attempts in one hour. Its [results](https://github.com/adamholter/redstone-bench/blob/127b8efd4e3b9c60d4312435ab3f3da64de26b77/docs/RESULTS.md) include a 16-volume 2×2. The 56-volume 3×3 in the reference column is a Redstonepedia seed. Keep the seed separate from the agent outcomes.

The [verifier](https://github.com/adamholter/redstone-bench/blob/127b8efd4e3b9c60d4312435ab3f3da64de26b77/bench/verify.py) distinguishes placement order and raw state loading. The project documents an earlier bug in which changing the lever by command omitted the attached block’s update. Add a test that detects that omission. The [3×3 task](https://github.com/adamholter/redstone-bench/blob/127b8efd4e3b9c60d4312435ab3f3da64de26b77/tasks/door_3x3.json) has three cycles and a 400-tick timeout. No position sweep or random-tick test is claimed. Use its fixtures as regression inputs with attribution, and compare scoring rules before comparing sizes. The repository excludes Minecraft textures from its license.

## 3. Evolutionary discovery and composition

**Jogobeny’s piston doors.** The [MIT project](https://github.com/jogobeny/Minecraft-Piston-Door-Optimization-via-Evolutionary-Algorithms/tree/f0d66354d89517cd032a2ed75afb1a5ff957af24) and [demonstration](https://www.youtube.com/watch?v=PelEJKgLjdo) describe a symmetric three-high door, labeled 3×2 upstream. It evolves one side. The documented setup uses 100 individuals for 300 generations, Paper 1.21.11 with Java 21 and FastAsyncWorldEdit 2.14.4 snapshot. The [pipeline](https://github.com/jogobeny/Minecraft-Piston-Door-Optimization-via-Evolutionary-Algorithms/blob/f0d66354d89517cd032a2ed75afb1a5ff957af24/src/pipeline.py#L320-L451) batches candidates, deduplicates genotypes, places and removes a torch and waits in wall time. The [evolution loop](https://github.com/jogobeny/Minecraft-Piston-Door-Optimization-via-Evolutionary-Algorithms/blob/f0d66354d89517cd032a2ed75afb1a5ff957af24/src/pipeline.py#L492-L504) uses equal crossover and mutation probabilities.

The [fitness function](https://github.com/jogobeny/Minecraft-Piston-Door-Optimization-via-Evolutionary-Algorithms/blob/f0d66354d89517cd032a2ed75afb1a5ff957af24/src/pipeline.py#L120-L197) scores the best perimeter column across two snapshots. It awards partial credit, checks torch survival and adds at most 0.05 for sparsity after full column credit. A fully scored column can still fail when reflected, powered from a common input or cycled. Reuse the score as a cheap baseline and report how many halves survive assembly. A nominal population × generations product overstates new unique evaluations when duplicates recur. Report measured counts.

**GoodAI’s EvoCraft result.** [GoodAI’s announcement](https://www.goodai.com/goodai-scientist-wins-the-evocraft-minecraft-open-endedness-challenge/) and the [EvoCraft project list](https://github.com/real-itu/Evocraft-py/blob/892ddbc940f5973c1d50976b7908bd709d64c01a/README.md#L141-L149) identify Nicholas Guttenberg’s entry as the 2021 winner. [GoodAI’s MIT implementation](https://github.com/GoodAI/EvocraftEntry/blob/03f778db62ede742b899612171fbd8cbdf45713b/perform_experiment.py#L50-L95) probes four inputs in 16 combinations and then reverse order. The [response signature and composition code](https://github.com/GoodAI/EvocraftEntry/blob/03f778db62ede742b899612171fbd8cbdf45713b/perform_experiment.py#L509-L683) stores distinct observed output patterns, predicts connected modules and tests candidates. Pistons are optional in the palette. The award supports automated discovery of redstone behaviors. There is no door record in this evidence.

[The original EvoCraft interface](https://github.com/real-itu/Evocraft-py/tree/892ddbc940f5973c1d50976b7908bd709d64c01a) uses Python, gRPC, Java 8 and SpongeVanilla 1.12.2, with spawn, fill and read operations. Its [paper](https://arxiv.org/abs/2012.04751) describes the broader open-ended research platform. No top-level license was identified for this interface at the inspected revision. Reuse the experiment design with the project's clocked harness. Keep ordered output traces and reset signatures, compare novelty selection with the same mutation operators and store cases where a predicted composition fails after placement.

## 4. Additional reuse decisions

These were source and documentation reviews. No package below was added as a dependency by this review. For layout tools without a declared game version, modern block-state compatibility, directional behavior, quasi-connectivity, zero ticks and piston support remain unverified.

| Project | What it offers | Decision |
|---|---|---|
| [Ariza-Sun/minecraft-redstone-agent](https://github.com/Ariza-Sun/minecraft-redstone-agent/tree/adce8476624dea5735df938c740e01f00f76375f), MIT | Node 20+, Java 1.20.4, logic checking, steady-state simulation, local patches, live truth tables. Offline sample is mocked. | Reuse the error format and rollback criterion for combinational tasks. Recheck time-dependent circuits with recorded traces. |
| [RyanRana/minecraft-circuts](https://github.com/RyanRana/minecraft-circuts/tree/eb9d6edf654a00f30c7cd012e3aefef13bc44fb6), MIT | Node 18+, netlists or Verilog via Yosys to placements, port positions and block lists. D flip-flops map to latches. | Candidate generator for simple gates. Validate sequential semantics independently. No live simulation or pinned Minecraft release claimed. |
| [PERSHING](https://github.com/qmn/pershing/tree/ec3cc87d9bfb7ca0cf1da1449d695c36df548309) and [Dewey](https://github.com/qmn/dewey/tree/f944c22d4630a02dc164ba564253f427b8d7ff26), BSD-2-Clause | BLIF logic placement and routing, Python 2.7 tooling and a later C implementation. Dewey documents vertical interconnect failures. | Compare cell placement and congestion on the same small netlist. Avoid the legacy world inserter. No modern Java target established. |
| [Chengyuan Ma’s ILP study](https://danglingpointer.fun/posts/Minecraft%20ILP) | Optimizes logic placement and wire delay in a grid with idealized 3×2×3 cells. The author reports no in-game build and an unresolved high-fan-in failure. | Use the mathematical outline for relaxed cost estimates only. Establish soundness before pruning with any bound. No software license inferred. |
| [Google OR-Tools](https://github.com/google/or-tools/tree/017b6e219a35be26bc8ae6ce5b23218e8f606549), Apache-2.0 | CP-SAT integer and Boolean constraints, independent of Minecraft. | Consider a comparison for bounded scheduling only after the existing Z3 and Varisat models agree on small movement traces. It supplies no game semantics. |
| [Breina/MC-ticker](https://github.com/Breina/MC-ticker/tree/06f16490ce5b113dd9a58a580da2a404d395d8b1), license unidentified | Java reflection into a Minecraft jar, schematics, GUI stepping and buffered rewind. Repository activity observed in 2016. | Keep the replay idea. No modern headless Java 26.3 conformance or performance evidence established. |
| [Contraptify](https://contraptify.com/) | The developer’s AI-assisted 2×2 example distinguishes a passing simulation from the need for a covering wall. The gallery also includes a 3×3. | Add a visibility test and count required walls. Gallery entries alone establish neither AI origin nor a comparable record. No integration or software license assumed. |

## 5. How the research agent revises the goal

When a new source changes the next experiment, record the date, revision, rules, artifact, reproduction status and practical consequence in this review. Amend [the living addendum](../GOAL_UPDATES.md) with a measurable test and state what remains unknown. A failed replication is useful evidence. Keep superseded findings and identify the reason for the change. Update the record register separately only after category and provenance review.
