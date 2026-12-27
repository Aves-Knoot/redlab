# Compact logic study

Run `./redlab logic-study .runs/logic` from a fresh output path. The study generates circuits without importing a reference build, places the components, tests a separate dust output, then ranks passing circuits by volume and occupied count. These are conventional circuit functions in a small search space. There is no claim of novelty or a record.

## Test contracts

Each click is a lever use on tick 1 of a 12-game-tick interval. Tests inspect the wire at the end of **every** game tick, including quiet periods. High requires strength 15 and low requires strength 0. All physical components and supports are included. A temporary stone platform below the construction is removed before the first click. The warmup verifies every specified cell and checks for leftover platform blocks.

| Target directory | Expected output |
|---|---|
| `t_flip_flop` | Toggle on the second tick of each rising edge. Retain state through both falling edges. The four-click sequence ends low. |
| `pulse` | Hold high on ticks 2–3 after each input change, then return low. |
| `wide_pulse` | Hold high on ticks 6–9 after each input change, then return low. This target converts a lever edge to a wider pulse. It does not accept an arbitrary input pulse. |
| `memory` | Use distinct data and lock levers. Write one, lock, clear data and wait. Unlock to write zero. Lock again, raise data and wait. Clear data before releasing the lock. Verify retention in both states and the transition back to zero. |

## Search and comparison

The program varies one or two cells between the data lever and output wire. The memory trial instead uses one inline cell and a perpendicular second cell next to its lock input. Each cell has 19 options. Three are empty, stone or waxed copper bulb. The other sixteen are four horizontal facings each for an observer, comparator, delay-1 repeater or delay-2 repeater. Each occupied component gets its own stone footing. Rotations stay distinct. The exact sweep covers only these placements, timings and initial conditions.

The study simulates two cycles per candidate using the Rust engine in process. Each winning circuit gets twelve cycles in a separate run. The output contains the complete evaluation table, a layered layout, the test protocol, provenance and three round-tripped schematic formats. Any simulator failure stays in the table with a diagnostic and cannot win.

Three policies replay the same table with a budget of 48 distinct proposals for each seed from 1 through 64. Random samples a seeded permutation. Hill climbing tries single-slot changes around its best result, accepting improvements in failed checks, then volume, then block count. When no unevaluated neighbor remains, it restarts. The feed-forward policy tries cells facing the expected signal source first, preferring shorter paths within each priority. It uses geometry alone. None of these policies reads a candidate's score before proposing it. This comparison measures evaluation counts, independent of caching or JVM startup. It favors the simple feed-forward geometry used here. It cannot establish performance on feedback-heavy circuits or mechanical layouts.

## Measured results

The [complete search tables and candidates](../evidence/logic-study.zip) include **1,501 candidate and target pairs**, with no unsupported simulator results. The same physical layout can be tested under more than one contract. A second run reproduced all evaluation tables, layouts, protocols and Sponge files byte for byte. Timestamps and timings naturally differ.

A single Rust worker ran the release binary on the Intel i5-8257U MacBook Pro. The full study took 2.01 seconds with 10,100,736 bytes maximum resident memory measured by macOS `/usr/bin/time -l`. Per-target rates below include generation, in-game item placement, simulation and scoring. They exclude writing files, policy replay, the longer winner checks and real Minecraft. This is a short run, with no claim about sustained thermal performance.

| Target | Passing in the sweep | Simulated pairs/s | Dimensions | Occupied | Random | Hill climb | Feed-forward |
|---|---:|---:|---|---:|---:|---:|---:|
| T flip-flop | 1/380 | 968 | 4 × 2 × 1 | 8 | 10 | 3 | 64 |
| Pulse | 3/380 | 1,420 | 3 × 2 × 1 | 6 | 12 | 44 | 64 |
| Wider pulse | 1/380 | 929 | 4 × 2 × 1 | 8 | 5 | 2 | 64 |
| Memory | 2/361 | 422 | 3 × 2 × 3 | 10 | 13 | 8 | 64 |

The last three columns count seeds that reached the smallest passing volume and occupied count in this sweep. The feed-forward priority group contains only 42 candidates for each inline task and 36 for memory. All four selected circuits fall inside that group, so the 48-proposal budget guarantees those hits here. The randomized and local policies found any pulse circuit in 31 and 45 seeds respectively. A solid block after an observer transmitted the pulse successfully in simulation. Replacing that block with air gave the intended failing control. Hill climbing alone was less effective than random selection on three of the four targets.

**Build interpretation.** The T flip-flop reads a waxed copper bulb through a comparator. The short pulse uses one observer watching a lever. The wider pulse adds a delay-2 repeater. The memory circuit uses a delay-1 repeater in the data path and a comparator facing the lock lever on the side branch. A delay-1 repeater also passed the simulated lock-branch contract. Only the selected comparator version is used for differential testing.

## Differential checks

For each selected circuit, `verify --matrix` loads the exported Sponge file. It exercises four horizontal rotations and their mirrors at (0,100,0) and (15,100,−1). The scaffold raises the actual operating layer by one block. The capture uses the official Java 26.3 server GameTest harness. Each archive includes the initial schematic, full protocol, fixture definitions, both sets of traces, per-trial results, materials and file digests. The status in the generation provenance records the point before GameTest. Consult `results.json` for the differential outcome.

```bash
target=t_flip_flop
./redlab verify ".runs/logic/$target/build.schem" ".runs/logic/$target/protocol.json" \
  ".runs/check-$target" --matrix
```

| Evidence | Passing cases | Assertions per case | Ordered events across all cases per backend |
|---|---:|---:|---:|
| [T flip-flop](../evidence/logic-t_flip_flop.zip) | 16/16 | 588 | 60,000 |
| [Pulse](../evidence/logic-pulse.zip) | 16/16 | 297 | 60,816 |
| [Wider pulse](../evidence/logic-wide_pulse.zip) | 16/16 | 300 | 73,744 |
| [Lockable memory](../evidence/logic-memory.zip) | 16/16 | 1,467 | 94,576 |

All 64 trials passed, with 42,432 checks and 289,136 matching ordered events per backend. This covers the listed inputs, fixed cadence, construction sequence and finite retention periods. These captures do not test reload persistence, arbitrary clock rates, competing neighboring mechanisms or survival player access.
