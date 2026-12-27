# Replaying a published 2×2 piston door benchmark

The [Schem-at Nucleation corpus](https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/benchmarks/schematics/README.md#mechanical) publishes a one-lever door and exact expected timings. This makes it a measurable target for the project's exposed 2×2 mechanism. This is a **behavioral benchmark**. It has no leaderboard rank. The smaller variant is derived from that circuit, so matching it gives no evidence of independent invention or generalization to unfamiliar designs.

| Java 26.3 replay | Operating box | Volume | Placed blocks | Four resting door blocks | All four cells air |
|---|---|---:|---:|---:|---:|
| [Original Nucleation schematic](../records/door/piston_door2x2.schem) | 8 × 5 × 1 | 40 | 31 | Tick 3 | Tick 1 |
| [Smaller adaptation](../discoveries/door-2x2/build.schem) | 6 × 5 × 1 | 30 | 24 | Tick 3 | Tick 1 |

All **64 paired cases passed** on Java 26.3, with 36,608 cell checks and 443,380 ordered events per backend. A second comparison during packaging matched the initial states after sorting and the raw event sequences in order across all 64 pairs. The [evidence archive](../records/door/evidence.zip) holds the protocols, resolved fixtures, scores, simulator traces and corresponding server traces. The replay used Redlab `e349f1d` and Tickwright `5ad71da4b5449da3605185c91049beb7459fe28a`.

## Counting and inputs

Use file coordinates starting at zero. Both builds have depth one. Count the input, every support, all wiring and all occupied positions swept by the moving assembly. Empty cells within those extrema count toward volume. Initial material count excludes air, moving intermediates and piston heads. These dimensions and counts are project measurements derived from the schematics.

- The [original file](https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/benchmarks/schematics/mechanical/piston_door2x2.schem) is 10 × 5 × 1 with 32 occupied blocks. It carries an isolated chest at x=0 and an air gap at x=1. The chest documents the benchmark. It stays in the simulation, outside the measured mechanism at x=2…9. The lever at (2,4,0) controls the iron blocks at x=5,6 in the closed state. The aperture spans y=1,2.
- The adaptation includes four footings, four sticky pistons, four smooth stone panels, a six-block lintel, five dust and one lever at (0,4,0). The aperture is x=2,3 and y=1,2. It has two open cells under the aperture where the original has a floor. The reduction of 25% in volume holds for this four-cell benchmark. A walkable floor is outside its requirements. Adding two floor blocks inside the same box would change the occupied count to 26 and require retesting that variant.
- The [Wiki's 24-volume example](https://minecraft.wiki/w/Tutorial%3APiston_uses) is a separate geometric target. The project's 24 **occupied blocks** in a 30-cell box do not match it. The tested contract permits exposed mechanisms and requires neither flush placement nor a seamless hallway.

## What the test observes

The [published test](https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/crates/nucleation/examples/gen_benchmark_schematics/mechanical.rs#L62-L117) reads four bits. A [resting block](https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/crates/nucleation/src/simulation/typed_executor/backend.rs#L411-L423) sets a bit. A moving piston counts as neither solid nor air. The source expects the last closing change at game tick 3 and the last opening change at tick 1. These ticks are measured from the input click, with that tick numbered 1. The walkability of moving geometry, complete retraction and the earliest safe next click are separate questions.

[The replay](../records/door_match.py) uses two fresh schematic starts, with one lever per design.

1. Alternate the lever every ten game ticks for four cycles. Check all four cells at the end of **every** tick. Require moving pistons on closing ticks 1 and 2 and the correct panel material from tick 3 through 10. Require air throughout each opening interval. This strengthens the original occupancy test and yields 320 checks per case.
2. Hold the input high through tick 103. Check closure on tick 3 and for another 100 ticks without interruption. Check the inverse state for a further 103 ticks. This fixed observation window exercises the published closed hold and adds a long reopening phase. It is not an unbounded quiescence test. This yields 824 checks per case.

For each pair, test four rotations and their reflections at both (0,100,0) and (15,100,−1). Every scenario starts from a schematic paste. The [separate construction experiment](../discoveries/door-2x2/README.md) addresses item placement only for the smaller design. Neither experiment establishes complete survival construction, arbitrary input cadence, reload stability or a public record.

## Reproduce

The runner uses the project's redlab launcher by default. Pass `--binary PATH` to use a prebuilt executable with the toolchain on PATH. Run from the repository root and select a new output directory each time.

```sh
./redlab --help
python3 -B records/door_match.py verify .runs/nucleation-match --matrix
python3 -B -m unittest discover -s records -v
```

Use `validate` for a simulation-only rehearsal. Without `--matrix`, run only the first position and orientation. The runner pins both file hashes and writes its generated protocols next to the evidence. The imported schematic is byte-identical to the upstream file at commit `0454f251749661b679aa2c515d502dea580cdd4d` and is distributed under the [Schem-at MIT notice](../fixtures/nucleation/LICENSE). Its documentation books are represented as item stacks in the simulator. Their contents play no role in the test.
