# Research plan and interfaces

1. Pin a CPU backend after inspecting APIs, licenses, conformance coverage and measured costs. Compare the primary simulators and the narrower synthesis tools separately.
2. Import a Nucleation piston changeover switch. Exercise lever clicks, replay both output wires and the moved block, compare with a fresh Minecraft GameTest world and round-trip the three interchange formats. Require this before investing in optimization.
3. Generate bounded mechanisms from desired motion, then search for their control path. Independently check survivors. Store deterministic identifiers, experiment settings and the candidate archive.
4. Compare random and local baselines under equal evaluation limits. Minimize known waste. Keep geometry constraints explicit and preserve failed experiments.
5. Extend mechanics to doors. Require repeatability and construction evidence. Split current records by exact rule and version, then run budgeted campaigns. Benchmark again before widening the architecture.

## Pipeline

The pinned Tickwright Rust libraries handle schematic I/O, transforms, event propagation and ordered trace comparison. The static file and a separate JSON test describe a run. Inputs are lever uses. A check samples an end-of-game-tick state, requiring the named block and every specified property. Positions are relative to the file. Apply the same transform to the expected states and inputs. Test the full set of rotations and mirrors without assuming they are equivalent.

The Python driver only orchestrates batches. Cargo metadata locates the matching Java harness. It runs the official server's GameTest classes in a temporary world. Keep the monitored fixture free of experimental flags, custom update limits and seeded entity tracking. Initial schematic pastes use quiet placement. Treat survival construction and reload evidence as separate requirements. A server capture by itself gives no success credit. Require the entire expected state sequence on both sides and ordered trace agreement, including initial state, tick count, version, identity and origin. A rejected case stays available for inspection.

## Bounded generation

The extender grammar reserves a piston base and two positions for the payload. It chooses one of four horizontal orientations, a piston type, one of nine off-path lever locations, then no relay or one of five relay choices in another free cell. This yields 4 × 2 × 9 × (1 + 8 × 5) = 2,952 discrete configurations. The construction includes a stone support under each initially placed component. The empty endpoint contributes to volume and has no support requirement. The seed sets the permutation. A compact gene, family version and protocol configuration identify an experiment. Each worker creates independent fresh simulations. Batch boundaries guarantee deterministic reduction and permit restart from the last checkpoint. No claim of coverage beyond this grammar is warranted.

The door study holds the opposite-facing piston topology fixed and varies lateral margins, supports, wire ends and lever position. It orders trials by volume and occupied count after correctness checks. A successful trial must still pass the independent verification command. The simulation and server share the same observation contract. They evaluate distinct physical execution paths, so limitations of the observation contract apply to both.

## Paired-door generation

`src/synthesis/mechanics.rs` enumerates two to four payload rows per side, with one driver per disjoint moving group. Search uses two shift masks and direction-specific transitions, then reconstructs a serial path through a completely filled aperture and back to empty. The filter deliberately excludes coupled cross-seam pulls, overlapping groups, moving lintels and out-of-plane motions. This graph cannot prove physical realizability or completeness.

`src/synthesis/build.rs` couples a candidate to a lever, stone shoulders and a path of dust with an optional repeater. The screen uses item actions to place blocks. The finalist records the observed dust connections, repeats full construction checks and compares all cells at reset, including supports. The Rust simulator and the separate Java capture remain authoritative for their respective stages. Keep the serial witness and executed block-event ordering separate. The [paired report](discoveries/paired-2x3/README.md) links both.

## Campaign protocol

The [controller](scripts/campaign.py) schedules bounded jobs and checkpoints compact genes and scores in SQLite. The [Rust worker](src/synthesis/worker.rs) stays alive across batches. Its initial response describes grammar 1, version, actuator masks and route counts. A batch supplies one target and a list of genes. Candidate order is stable across worker counts. Only promotion asks for full layouts and construction protocols.

IDs hash the grammar version, target and edits or generator indices. Preserve the old enumeration order or bump the grammar before any change to the mapping. Independent campaigns can merge results by ID. The merger rejects inconsistent scores. Keep observed server status separate from simulated rank. The [campaign guide](docs/CAMPAIGNS.md) describes system boundaries.
