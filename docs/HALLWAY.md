# Permanent-floor 2×2 door in a stone hallway

**Java 26.3 reproduced the published 30-volume, 1-tick opening and 3-tick closing figures.** The [floor adaptation](../discoveries/door-2x2/floor/build.schem) passed all 144 cycles across 18 enclosed placements. The original Piston Door Bench Python grader accepted the recorded observations at the headline position and all 11 robustness placements. This is a local replay with our GameTest harness. It matches the [Haiku](https://github.com/amilcodes/mc-evals/blob/126b4e6694b73b90437d474d3751b1de6fa9be9b/runs/bench/w2/w2-2x2-haiku-a/result.json) and [Sonnet](https://github.com/amilcodes/mc-evals/blob/126b4e6694b73b90437d474d3751b1de6fa9be9b/runs/bench/w2/w2-2x2-sonnet-a/result.json) figures for this benchmark. The mechanism descends from the [Nucleation comparison](DOOR_COMPARISON.md). No new discovery or community ranking follows.

[Door in benchmark coordinates](../records/hallway/door.json) · [Timing and counts](../records/hallway/results.json) · [Grader replay](../records/hallway/grader-replay.json) · [Complete evidence](../evidence/hallway.zip)

## Material and space

The floor fills all six cells below the mechanism. Replacing the four smooth-stone panels with stone gives an all-stone border at open rest. All eight face-adjacent frame cells were stone after each opening, corners excluded. The six-wide door uses 16 stone, four sticky piston bases, five dust and one unpowered floor lever. Its four piston heads add occupied cells at closed rest.

| Counting rule | Open cells | Closed cells | Swept box | Volume |
|---|---:|---:|---|---:|
| Benchmark, excluding lever and walls | 25 | 29 | 6 × 5 × 1 | 30 |
| All operating blocks including lever | 26 | 30 | 6 × 5 × 1 | 30 |
| Entire enclosed test structure | 402 | 406 | 6 × 5 × 48 | 1,440 |

The [rulebook](https://github.com/amilcodes/mc-evals/blob/126b4e6694b73b90437d474d3751b1de6fa9be9b/grader/pdgrader/rules.py) reserves the full passage through a 48³ test region. At depths −24 through +23 excluding zero, we kept 188 interior cells air and 376 shell cells stone. The checker rejects any observed write to those cells, floor movement and any non-air write outside the operating box. Removing all test walls at the headline position produced identical input and operation events, including all 21,008 updates. The floor and roof supports remain in the counted box. The wall-removal experiment covers one position.

## Timing and repetition

The [kernel](https://github.com/amilcodes/mc-evals/blob/126b4e6694b73b90437d474d3751b1de6fa9be9b/grader/kernel/src/pd/PdKernel.java#L346-L402) samples the aperture immediately after the lever changes and before advancing time. We reconstructed that sample from the input phase. Subsequent samples include all updates of the corresponding game tick. The [grader](https://github.com/amilcodes/mc-evals/blob/126b4e6694b73b90437d474d3751b1de6fa9be9b/grader/pdgrader/grade.py#L148-L169) uses the first sample from which the required pattern persists. The initial open state closes first.

| Movement | Instant (0) | Tick 1 | Tick 2 | Tick 3 | Last machine change |
|---|---|---|---|---|---:|
| Close | Air | Moving | Moving | Stone | 3 |
| Open | Stone | Air | Air | Air | 3 |

Every sample shown applies to all four aperture cells. On the project clock the first lever input is tick 21, with closure on 23. The second input is tick 85 and the opening is clear by the end of 85. Full machine reset occurs on tick 87.

Each trial spans 1,187 ticks. After 20 quiet setup ticks, the additional delays before the 16 clicks are 0, 1, 2, 3, 5, 7, 11, 13, 4, 6, 9, 10, 17, 19, 23 and 29. Each movement needed three ticks before the mechanism stopped changing, then 20 quiet ticks and 40 more held ticks. The checker recalculates the last change and requires the click schedule to agree. Every open state exactly reproduced the initial grid and every closed state repeated its first closed grid.

The headline aperture begins at (0, 100, 0). Eight translations and three half-turn placements reproduce the [robustness suite](https://github.com/amilcodes/mc-evals/blob/126b4e6694b73b90437d474d3751b1de6fa9be9b/grader/pdgrader/grade.py#L229-L271). Six extra trials cover the remaining quarter turns and reflections at the headline position. TickWright and the server agreed on all 377,808 ordered events in these enclosed trials, 398,816 including the wall-free control. The engine and server traces were scored separately. The server sampled entities after every tick. No drops or other non-player entities were observed.

## Reproduction and limits

The archive contains the open layout, placement protocol, resolved hallway fixtures, simulator and server traces, per-flip measurements, filtered capture summary and SHA-256 inventory. Check it offline from the repository root.

```sh
python3 -B records/hallway/check.py
python3 -B -m unittest discover -s records -p test_check.py
```

For the optional source cross-check, pass a local copy of [mc-evals at 126b4e6](https://github.com/amilcodes/mc-evals/tree/126b4e6694b73b90437d474d3751b1de6fa9be9b). The [adapter](../records/hallway/reference.py) checks hashes before loading the four Python files. It feeds the original grader the observed Java states at the sampling points in its own job schedule. It uses no modified physics and does not execute the upstream Java kernel.

```sh
python3 -B records/hallway/reference.py path/to/mc-evals
```

For a fresh run with the project's [Java 25 and Rust setup](../README.md), provide prebuilt `redlab` and `examples/control_trace` executables under `target/release` or supply their common parent via `--bin-dir`. Use fresh output paths.

```sh
python3 -B records/hallway/check.py --run .runs/hallway --archive .runs/hallway.zip
```

Redlab simulates construction of the [floor layout](../discoveries/door-2x2/floor/layout.json) to resolve each orientation. We used the attained open state for a quiet server paste with the walls in place. The source kernel performs separate shape and neighbor updates at placement. The local engine refreshes wire shapes and issues self-updates. Initial states agreed and no recorded writes occurred in the first 20 ticks. The [existing floor construction run](SOLID.md) tests item placement separately. Construction inside the finished hallway, world reloads and physical access to the lever remain untested here. Entity tracking fixes random seeds and disables random ticks and natural spawns during capture. The fixture uses no random-ticking blocks. End-of-tick entity checks cannot exclude a transient entity that vanished within one tick.
