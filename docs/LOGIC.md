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
