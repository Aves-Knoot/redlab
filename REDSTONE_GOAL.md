# Working goal for this chat

## Primary objective · 2026-12-27

Following the user's clarification, pursue a **size world record for a fully seamless 3×3 piston door in vanilla Java Edition**. A qualifying improvement in either of two categories meets the competitive objective. Track them separately.

- **Entityless.** Aim for at most 55 blocks of bounding volume against the historical 56. Retain the original strict ban on auxiliary operating entities and document any differences from community restrictions.
- **Entities allowed.** Aim for at most 54 against the [listed 55](https://redstonesquid.com/builds/9241). Track the type, count, placement, motion, persistence and version requirements of every entity. A smaller entityless design can also qualify here if it meets all the rules.

These are provisional search cutoffs. Recheck the [category evidence](docs/RECORDS.md), exact rules and current leaders before comparison. Count the operating envelope and report input, supports, moving parts and required clearances explicitly. Record both the project and category measurements when they differ. A tie, an unwired layout or a reproduced benchmark does not establish a new record.

Prioritize compact 3×3 mechanics, routing and vanilla verification when allocating search time. Keep other tasks as test cases for the reusable engine and secondary research. This priority supersedes the suggested initial split in section 6. Section 7's entity restriction applies to the entityless track. Preserve the other requirements and milestone gates, including independent verification. No record submission or announcement is authorized.

Read [GOAL_UPDATES.md](GOAL_UPDATES.md) as part of this objective on every continuation. It contains the current research priorities, experiments and verification gates. The user authorized the prior-art agent (workstream E) to amend that part of the goal based on research. Keep a dated record with sources, rationale and concrete tests. Integrate its changes into the main worktree as they arrive. The four technical workstreams below retain their responsibilities. The research agent may refine how to pursue these 25 sections while retaining the full mission and all acceptance criteria.

A sixth agent named Sol uses GPT-6.2-Sol to review progress periodically during active work. Route chat questions addressed to Sol to that reviewer without interrupting technical workers. Sol has no editing role.

The [original pasted brief](originals/REDSTONE_GOAL.md) is preserved verbatim below.

---

# Project: Autonomous Minecraft Redstone Discovery Engine

## 1. Mission

Design, implement, test, and continuously improve an autonomous computational research platform capable of discovering original, record-breaking redstone contraptions in Minecraft Java Edition.

The ultimate objective is not merely to generate functioning redstone circuits. It is to computationally discover contraptions that outperform the best publicly documented human-designed contraptions in size, speed, efficiency, or other recognized record categories.

A particularly ambitious target is beating the historical 56-block-volume record for an entityless, fully seamless 3×3 piston door.

However, the system must not be narrowly restricted to this particular challenge. It should be a reusable discovery platform capable of attacking multiple redstone optimization problems and identifying categories with the highest likelihood of meaningful breakthroughs.

Prioritize genuine discoveries over impressive-looking infrastructure.

## 2. Hardware and platform requirements

The primary development machine is:

- 2019 Intel MacBook Pro 13-inch.
- Intel Core i5-8257U, 4 physical cores and 8 threads.
- 16 GB LPDDR3 RAM.
- Intel Iris Plus Graphics 645.
- macOS Tahoe on Intel x86-64.

A more powerful secondary machine will eventually be available:

- Intel Core i7-11700K.
- 32 GB DDR4 RAM.
- NVIDIA RTX 5090.
- Windows 11.

The project must:

- Run natively on Intel macOS.
- Support Windows and Linux where practical.
- Operate headlessly without rendering Minecraft.
- Prioritize CPU performance initially.
- Support configurable worker counts.
- Support checkpointing and resumption after interruption.
- Avoid excessive memory consumption.
- Support optional GPU acceleration only when benchmarks demonstrate meaningful benefits.
- Support future distributed execution across multiple computers.

The core discovery engine should preferably be implemented in Rust.

Use Python where advantageous for prototyping, mathematical optimization, analysis, and experimentation. Do not introduce Python overhead into performance-critical simulation loops unnecessarily.

## 3. Existing open-source software

Do not reinvent infrastructure that already exists.

Immediately investigate, build, benchmark, and evaluate these projects:

### Primary candidates

- https://github.com/httptim/tickwright
- https://github.com/Schem-at/Nucleation
- https://github.com/Ziacud/redstone-sim

### Secondary candidates

- https://github.com/azazo1/redstone-rs
- https://github.com/itsfrank/MinecraftHDL
- https://github.com/jix/varisat
- https://github.com/Z3Prover/z3
- https://github.com/gnembon/fabric-carpet
- https://github.com/MCHPR/MCHPRS

Research additional relevant open-source projects independently, particularly projects specializing in:

- Minecraft piston simulation.
- Accurate block update ordering.
- Redstone circuit synthesis.
- Schematic parsing and manipulation.
- Automated constraint solving.
- Genetic programming.
- Evolutionary optimization.
- Quality-diversity algorithms.
- Automated Minecraft testing.
- Efficient discrete-event simulation.

Do not assume a simulator is accurate simply because its documentation claims accuracy.

Evaluate each candidate for:

1. Supported Minecraft versions.
2. Mechanical accuracy.
3. Sticky piston and piston movement support.
4. Quasi-connectivity support.
5. Observer timing.
6. Zero-tick interactions.
7. Location-dependent and direction-dependent behavior.
8. Available APIs.
9. Headless execution.
10. Simulation performance.
11. Schematic import/export.
12. License compatibility.
13. Ease of integration.
14. Test coverage against actual Minecraft.
15. Maintenance status.

Where possible, integrate libraries directly rather than invoking external processes for every simulation.

Select the strongest existing implementation as the primary simulator. Retain an independent simulator or actual Minecraft as a verification backend.

Pin dependency versions or commits and maintain a THIRD_PARTY.md document and all required license notices.

Never silently copy copyrighted or incompatibly licensed code.

## 4. Agent orchestration

Use the maximum practical number of available Codex agents, targeting four independent workstreams.

### Workstream A: Simulation and performance

Responsible for:

- Evaluating existing simulators.
- Selecting and integrating the primary backend.
- Establishing simulator conformance.
- Profiling CPU and memory performance.
- Optimizing simulation throughput.
- Developing fast world initialization and reset.
- Supporting headless execution.
- Identifying and correcting simulation inaccuracies.

### Workstream B: Evolutionary discovery

Responsible for:

- Candidate representation.
- Genetic algorithms.
- Mutation and crossover.
- Novelty search.
- Elitism.
- Population management.
- Quality-diversity algorithms.
- Adaptive search strategies.
- Automated minimization.
- Experimental evaluation of search efficiency.

### Workstream C: Mathematical synthesis

Responsible for:

- SAT and SMT modeling.
- Constraint programming.
- Piston layout enumeration.
- Mechanical lower bounds.
- Collision and movement constraints.
- Symmetry reduction.
- Bounded model checking.
- Exact or exhaustive search where tractable.
- Hybrid solver and simulation approaches.

### Workstream D: Records, validation, and research tooling

Responsible for:

- Building the record database.
- Importing benchmark contraptions.
- Establishing objective scoring.
- Creating vanilla Minecraft validation.
- Implementing schematic export.
- Developing reproducibility tooling.
- Comparing results with public records.
- Generating research reports.
- Independently auditing the other agents' work.

The lead agent must coordinate architecture, interfaces, dependencies, integration, and milestone acceptance.

Use separate Git branches or worktrees when available. Avoid overlapping modifications. Maintain shared documentation describing interfaces and decisions.

If fewer agents are available, preserve these workstream boundaries and execute them sequentially.

## 5. Record database

Create a machine-readable database of publicly documented Minecraft redstone records.

Start with:

- https://redstonesquid.com/records/java
- https://minecraft.wiki/

Investigate relevant technical Minecraft community resources, public repositories, videos, and documented world-record submissions.

Respect source access rules and rate limits. Prefer existing exports or supported APIs. Where automated access is unavailable, create a manual import mechanism.

Each record should contain, when available:

- Record category.
- Creator.
- Source URL.
- Date established.
- Minecraft version.
- Bounding-box dimensions.
- Bounding-box volume.
- Actual block count.
- Opening time.
- Closing time.
- Required entities.
- Required special mechanics.
- Directional or locational restrictions.
- Survival constructibility.
- Other category-specific restrictions.
- Available schematic or world download.
- Verification status.

Keep historical and current-version records distinct.

Do not silently assume that a historical record remains the current record.

Support user-editable benchmark definitions so new records can be added without modifying the program.

## 6. Initial discovery targets

Implement support for multiple optimization objectives, beginning with:

- Single, double, and triple piston extenders.
- Compact T flip-flops.
- Pulse extenders.
- Pulse generators.
- Compact memory cells.
- 2×2 piston doors.
- 2×3 piston doors.
- 3×3 piston doors.
- Flush and seamless doors.
- Compact trapdoors.
- Faster opening and closing mechanisms.

Prioritize targets according to:

1. Potential for genuine record improvement.
2. Search-space tractability.
3. Availability of trustworthy benchmarks.
4. Simulation coverage.
5. Ease of automated verification.
6. Likelihood of producing reusable discoveries.

Do not spend the entire computation budget on the most difficult record.

A suggested initial allocation is:

- 60% toward promising, tractable record categories.
- 30% toward ambitious targets such as the entityless 3×3 door.
- 10% toward exploratory mechanics and experimental approaches.

Adjust these allocations automatically based on measured progress.

## 7. The 3×3 piston door challenge

Implement a dedicated research configuration for an entityless, fully seamless 3×3 piston door.

Use the historical 56-block-volume design as an initial benchmark, but verify the current applicable record before claiming improvement.

Initial target geometries may include:

- 5 × 11 × 1: 55 blocks.
- 6 × 9 × 1: 54 blocks.
- 4 × 13 × 1: 52 blocks.
- 5 × 10 × 1: 50 blocks.
- 5 × 5 × 2: 50 blocks.
- 7 × 7 × 1: 49 blocks.
- Other valid sub-56-block geometries identified by enumeration.

These are candidate bounding boxes, not assumptions that functional designs are possible within them.

The program must automatically reject geometries that cannot accommodate a legal mechanical layout.

Define exact category requirements using the technical Minecraft community's applicable rules.

The initial challenge should require:

- A complete 3×3 doorway.
- All nine required door-block positions occupied when closed.
- A completely unobstructed doorway when open.
- Full seamlessness according to the relevant category definition.
- Repeatable opening and closing.
- No auxiliary entities used to operate the door.
- No command blocks or commands required during operation.
- No modified gameplay mechanics.
- No hidden external wiring outside the measured build.
- No uncounted machinery, support blocks, or dependencies.
- Directional and locational independence where required by the category.

Invest significant effort in determining whether smaller mechanical layouts can exist before attempting to discover their wiring.

## 8. Search architecture: separate mechanics from wiring

Do not start with indiscriminate random placement of every possible Minecraft block.

Develop a hierarchical search architecture.

### Stage 1: Mechanical layout synthesis

Identify physically plausible arrangements of:

- Pistons.
- Sticky pistons.
- Door blocks.
- Movable structural blocks.
- Slime and honey where permitted.
- Blocks that act as signal carriers.

Determine whether an arrangement admits a legal sequence of piston operations that moves the contraption between its desired states.

Consider:

- Piston push limits.
- Collision constraints.
- Reachable block positions.
- Piston extension and retraction.
- Sticky piston block dropping.
- Moving pistons.
- Multi-stage piston extenders.
- Slime and honey interactions.
- Temporary occupancy.
- Block immovability.
- Available space for control circuitry.

An abstract mechanical sequence is not sufficient to declare a solution. It is an intermediate candidate that must later be realized by actual redstone.

### Stage 2: Timing synthesis

Discover legal operation schedules for promising mechanical layouts.

Optimize:

- Piston activation sequence.
- Signal pulse durations.
- Simultaneous operations.
- Tick delays.
- Reset timing.
- Opening and closing speed.

Consider non-obvious sequences rather than assuming conventional human-designed piston extenders.

### Stage 3: Wiring synthesis

Discover actual redstone circuitry capable of implementing the required timing.

Search using:

- Redstone dust.
- Torches.
- Repeaters.
- Comparators.
- Observers.
- Redstone blocks.
- Appropriate solid and transparent blocks.
- Copper bulbs and other version-appropriate components.
- Quasi-connectivity.
- Block update detectors.
- Other legitimate mechanics allowed by the selected category.

Allow mechanical and logical functions to share components.

Do not require strict separation between moving blocks and wiring. Compact designs may exploit components that serve different purposes during different stages of operation.

### Stage 4: Integrated optimization

Co-optimize mechanics, timing, and wiring once a functioning design has been discovered.

Perform local modifications, structural mutations, and global transformations to improve the design.

### Stage 5: Independent validation

Test successful candidates against actual Minecraft before reporting a discovery.

## 9. Evolutionary algorithms

Implement several competing optimization strategies, rather than relying exclusively on one genetic algorithm.

Investigate:

- Genetic algorithms.
- Evolution strategies.
- Simulated annealing.
- Beam search.
- Monte Carlo tree search where appropriate.
- Novelty search.
- MAP-Elites or other quality-diversity methods.
- Adaptive operator selection.
- Random restarts.
- Memetic algorithms combining evolution and local optimization.
- Large-neighborhood search.

Establish simple baselines first. Retain more complex methods only when they demonstrate measurable improvements.

Support mutations such as:

- Adding a block.
- Removing a block.
- Replacing a block.
- Rotating components.
- Changing repeater delay.
- Moving individual components.
- Moving groups of components.
- Mirroring subassemblies.
- Changing piston orientation.
- Replacing functional groups with alternative designs.
- Simplifying wiring.
- Replacing conventional circuits with equivalent unconventional mechanisms.
- Compressing one structural dimension.

Develop structural crossover methods that preserve functional subsystems where possible.

Avoid repeatedly rediscovering equivalent layouts.

Maintain multiple independently evolving populations to reduce premature convergence.

## 10. Candidate representation

Design a compact, efficient candidate format supporting:

- Three-dimensional block coordinates.
- Block types.
- Block state properties.
- Orientation.
- Initial state.
- Input specification.
- Expected output behavior.
- Target category.
- Minecraft version.
- Candidate provenance.

Distinguish static construction state from dynamic simulation state.

Use efficient internal representations such as:

- Packed block arrays.
- Integer block identifiers.
- Bitsets.
- Compact state encodings.
- Sparse storage where beneficial.
- Hashing for deduplication.

Do not store verbose JSON objects inside the innermost simulation loops.

Support serialization for persistence and cross-machine execution.

Implement symmetry reduction, but only treat transformations as mechanically equivalent when justified. Minecraft redstone can exhibit directional and locational differences, so careless canonicalization may discard valid discoveries.

## 11. Fitness functions

The discovery engine must support both hard constraints and graded fitness.

Hard constraints determine whether a final candidate qualifies as a valid design.

For piston doors, potential graded objectives include:

- Number of correctly placed door blocks when closed.
- Number of clear doorway positions when open.
- Ability to reach both states.
- Ability to repeat operating cycles.
- Similarity between intended and actual piston sequence.
- Number of block collisions.
- Number of illegal or unsupported states.
- Size of bounding box.
- Actual block count.
- Opening and closing time.
- Material complexity.
- Dependence on direction or location.

Reward partially functioning mechanisms in exploratory search.

However, a partially functioning mechanism must never be reported as a valid completed design.

Use lexicographic or Pareto-based objectives where appropriate.

For example, a candidate that is smaller but does not function is not a record.

For valid candidates, apply the actual objective and tie-breaking criteria of the selected record category.

Maintain Pareto frontiers where multiple competing objectives exist.

## 12. Mathematical and constraint-based search

Investigate using existing solvers such as Z3 and Varisat rather than implementing a new general-purpose solver.

Model suitable problems as:

- SAT.
- SMT.
- Constraint satisfaction.
- Bounded transition systems.
- Graph search.
- Combinatorial optimization.

Potential constraints include:

- At most one block occupying a position at a given time.
- Legal piston movement.
- Legal block transitions.
- Piston orientation.
- Maximum bounding-box dimensions.
- Opening and closing conditions.
- Legal intermediate states.
- Required reset behavior.
- Availability of positions for circuitry.
- Component support requirements.

Use incremental solving where applicable.

Investigate counterexample-guided refinement: generate candidates from a simplified model, test them using the accurate simulator, and use observed counterexamples to refine the model.

Do not claim mathematical impossibility based on:

- Exhaustion of a heuristic search.
- A solver timeout.
- A restricted component palette.
- An incomplete transition model.
- An arbitrarily limited operating sequence.

If an exact solver produces an unsatisfiability result, document precisely which assumptions, geometries, components, timings, versions, and mechanics it covers.

The ability to demonstrate a rigorous lower bound would be a valuable research result even if no new record is found.

## 13. Simulation accuracy

Simulation accuracy is non-negotiable.

A record-winning design may depend on extremely obscure mechanics that ordinary redstone simulators ignore.

Build comprehensive differential tests against Minecraft Java Edition.

Investigate and cover:

- Quasi-connectivity.
- Block update ordering.
- Scheduled ticks.
- Block event ordering.
- Shape updates.
- Observer detection.
- Sticky piston block dropping.
- Zero-tick behavior.
- Piston update skipping.
- Redstone torch burnout.
- Repeater locking.
- Power propagation.
- Slime and honey movement.
- Direction-dependent behavior.
- Coordinate-dependent behavior.
- Version-dependent behavior.

Explicitly track unsupported mechanics.

An unsupported mechanic must not silently be simulated incorrectly.

Implement simulator result classifications such as:

- Valid.
- Invalid.
- Unsupported.
- Timeout.
- Simulator divergence.
- Requires authoritative validation.

Use existing conformance fixtures wherever possible.

When discovering a discrepancy, capture a minimal reproducible test case and add it to the regression suite.

## 14. Authoritative Minecraft verification

Create a real Minecraft Java Edition verification harness using existing headless server, GameTest, Fabric, or equivalent tooling where appropriate.

Use the official server distribution. Do not redistribute proprietary Minecraft binaries.

Instrumentation may observe and record vanilla behavior, but must not alter the mechanics of the contraption being validated.

For promising designs:

1. Build the candidate in a clean test environment.
2. Initialize it using a legitimate construction procedure.
3. Verify its closed state.
4. Activate its normal input.
5. Verify its open state.
6. Activate its input again.
7. Verify its closed state.
8. Repeat numerous operating cycles.
9. Compare observed behavior with simulator predictions.
10. Export detailed traces.

Test relevant candidates across:

- Multiple world coordinates.
- Multiple orientations.
- Mirrored arrangements where applicable.
- World reloads.
- Relevant chunk placement.
- Different input timings within the category's requirements.

Test whether the design depends on an illegitimate preconfigured transient state that cannot be reached through normal construction and operation.

A candidate that only works in the custom simulator is not a world record.

## 15. Runtime optimization

Develop the search engine to maximize useful candidate evaluations per unit of computation.

Profile before optimizing.

Investigate:

- Persistent worker threads.
- Thread-local simulator instances.
- Reusable memory buffers.
- Efficient state reset.
- Batch evaluation.
- Early rejection.
- Event-driven simulation.
- Incremental simulation.
- Memoization of repeated subproblems.
- Duplicate detection.
- Compact block-state representations.
- Reduced allocations.
- Cache locality.
- Efficient hashing.
- Safe parallelism.

Avoid launching a new Minecraft server, Node process, or external executable for each candidate.

Implement staged evaluation:

1. Cheap structural validation.
2. Abstract mechanical feasibility.
3. Simplified or bounded simulation.
4. High-fidelity simulation.
5. Authoritative Minecraft verification.

Only use early-stage pruning when its assumptions are documented.

Allow exploratory modes that bypass restrictive heuristics to discover unexpected mechanics.

Benchmark the actual 2019 MacBook Pro.

An initial aspirational throughput target is 500 candidate evaluations per second for suitably small test cases, but do not sacrifice correctness to reach it. Measure actual throughput separately for different categories and simulation workloads.

Do not report synthetic benchmark results as real-world full-candidate search performance.

Track:

- Candidates generated per second.
- Unique candidates per second.
- Candidates rejected cheaply.
- Full simulations per second.
- Valid solutions discovered.
- Search improvement per million evaluations.
- Peak memory usage.
- Runtime.
- Sustained performance after thermal stabilization.

Investigate GPU acceleration later, particularly for batched structural checks and suitable simplified models.

Implement CUDA or another GPU backend only if its expected benefit justifies the complexity.

## 16. Autonomous research loop

The engine must run for extended periods without ongoing LLM involvement.

Implement a continuous loop that:

1. Selects a research target.
2. Chooses a search strategy.
3. Generates candidates.
4. Rejects impossible or duplicate candidates.
5. Evaluates promising candidates.
6. Updates fitness and novelty statistics.
7. Preserves useful intermediate discoveries.
8. Refines search priorities.
9. Validates high-performing candidates.
10. Writes checkpoints.
11. Continues until stopped or until a configured budget is reached.

Allow the user to configure:

- Maximum runtime.
- CPU worker count.
- Memory limit.
- Target categories.
- Evaluation budget.
- Search strategy.
- Random seed.
- Checkpoint interval.
- Verification frequency.

Make the system resilient to interruption and shutdown.

No paid API or LLM should be required during normal candidate generation or evaluation.

Optional AI-assisted research should operate at the strategy level, proposing new mechanisms, constraints, search operators, or experiments rather than examining every candidate.

## 17. Discovery provenance and novelty

Track where each candidate came from.

Record:

- Generating algorithm.
- Random seed.
- Parent candidates.
- Benchmark designs used.
- Mutations performed.
- Time of discovery.
- Software and dependency versions.
- Simulation version.
- Verification evidence.

Distinguish between:

- Reproducing an existing design.
- Independently rediscovering an equivalent design.
- Improving an existing design.
- Discovering a novel mechanism.
- Discovering a genuinely new record candidate.

Do not claim originality for imported designs or trivial transformations of existing work.

Credit original designers when using their contraptions as starting points.

Support both benchmark-seeded optimization and independent discovery from randomized or abstract mechanical layouts.

## 18. Artifact export

Every verified noteworthy candidate must be exportable in practical Minecraft formats.

Support, using existing libraries wherever possible:

- Litematica `.litematic`.
- Sponge `.schem`.
- Minecraft structure `.nbt`.
- Human-readable layered block diagrams.
- JSON candidate definitions.
- Material lists.
- Optional construction instructions.

For confirmed record candidates, automatically generate a reproducibility package containing:

- Schematic.
- Record category.
- Comparison against the documented benchmark.
- Exact dimensions.
- Block count.
- Opening and closing times.
- Minecraft version.
- Required mechanics.
- Input method.
- Validation logs.
- Simulation traces.
- Candidate provenance.
- Reproduction instructions.

Do not automatically publish or submit discoveries. Present them to the user for independent inspection and community verification.

## 19. User interface

Prioritize a functional command-line interface over a graphical application.

Provide commands equivalent to:

- Initialize project.
- Import record database.
- Import schematic.
- Validate schematic.
- Benchmark simulation engine.
- Start search.
- Resume search.
- Inspect search progress.
- List best candidates.
- Export candidate.
- Compare candidates.
- Verify candidate in Minecraft.
- Generate research report.

Provide clear search progress reporting with:

- Current target.
- Elapsed time.
- Unique candidates evaluated.
- Best validated design.
- Current record threshold.
- Improvements discovered.
- Evaluation rate.
- CPU and memory usage.
- Checkpoint status.

A simple local graphical dashboard or terminal UI may be added after the core system works.

Do not spend substantial time on frontend polish before demonstrating useful discovery capabilities.

## 20. Distributed execution

Design the architecture so that the MacBook and Windows desktop can eventually participate in the same research campaign.

Prefer simple, reliable mechanisms initially:

- Independent search workers.
- Shared candidate archives.
- Deterministic candidate identifiers.
- Mergeable discovery databases.
- Configurable independent random seeds.
- Deduplication.

A centralized coordinator or network service can be added when necessary.

Avoid overengineering distributed infrastructure before single-machine search performance is satisfactory.

## 21. Development milestones and acceptance criteria

### Milestone 0: Dependency evaluation

Deliver:

- Existing project comparison.
- Recommended simulator.
- Licensing analysis.
- Working build environment.
- Baseline performance measurements.
- Architecture document.

Acceptance requires actually building and testing the selected tools.

### Milestone 1: End-to-end verification

Demonstrate:

- Loading an existing simple redstone schematic.
- Simulating its operation.
- Programmatically scoring its behavior.
- Validating it using actual Minecraft.
- Exporting a working schematic.

Do not proceed with speculative optimization infrastructure until the complete pipeline works.

### Milestone 2: Automated discovery

Demonstrate automatic discovery of a functional redstone mechanism from generated candidates.

The resulting mechanism must be independently verified.

Do not satisfy this milestone by merely importing a known working design.

### Milestone 3: Competitive optimization

Demonstrate that the system can:

- Improve deliberately inefficient designs.
- Minimize existing functional contraptions.
- Rediscover competitive mechanisms.
- Match or approach established benchmarks in at least one tractable category.

Measure results against random-search and simple local-search baselines.

### Milestone 4: Advanced mechanical synthesis

Demonstrate:

- Automated piston layout generation.
- Legal movement sequence search.
- Wiring synthesis.
- Integrated simulation.
- Discovery of repeatable functioning piston doors.

### Milestone 5: Record hunting

Implement sustained searches across multiple public record categories, including the ambitious 3×3 target.

Produce verified candidate archives and progress reports.

A new world record is desired but cannot be guaranteed.

Success at this milestone requires a credible, functioning, independently validated research system capable of systematically searching for improvements.

### Milestone 6: Performance and research expansion

Improve throughput, experiment with additional search algorithms, identify novel mechanics, and investigate opportunities for distributed or GPU-accelerated execution.

## 22. Testing and code quality

Maintain professional engineering standards.

Require:

- Automated unit tests.
- Differential simulation tests.
- End-to-end tests.
- Seeded reproducibility tests.
- Candidate serialization tests.
- Schematic round-trip tests.
- Performance benchmarks.
- Regression tests for every discovered simulator discrepancy.
- Clear documentation.
- Consistent formatting.
- Static analysis.
- Continuous integration where practical.

Use established libraries rather than implementing unnecessary foundational components.

Do not create excessive abstractions, unnecessary microservices, placeholder subsystems, or large volumes of unused scaffolding.

Favor working, measured improvements over speculative architecture.

Maintain a changelog and a research log containing experiments, failures, and conclusions.

## 23. Repository and documentation

Maintain at minimum:

- README.md
- AGENTS.md
- ARCHITECTURE.md
- RESEARCH_LOG.md
- BENCHMARKS.md
- THIRD_PARTY.md
- A reproducible dependency configuration.
- Automated tests.
- Example search configurations.
- A record database.
- Instructions for installing and running on Intel macOS.

Update these documents throughout development so a new Codex session can resume work without losing context.

Use descriptive commits and preserve working states at important milestones.

## 24. What not to do

Do not:

- Rely primarily on an LLM guessing block arrangements.
- Perform blind brute force over the entire Minecraft block registry.
- Rewrite an accurate simulator without justification.
- Optimize only candidates per second while neglecting search quality.
- Confuse occupied block count with bounding-box volume.
- Report simulator-only results as actual world records.
- Exploit simulator bugs to produce impossible designs.
- Claim novelty without investigating existing designs.
- Claim mathematical impossibility without a defensible proof.
- Spend disproportionate time building dashboards.
- Silently discard promising unconventional mechanics.
- Automatically submit unverified or unapproved discoveries.
- Purchase cloud computation or paid services without user approval.

## 25. Operating instructions for Codex

This is an implementation task, not merely a request for a proposal.

Begin by inspecting the available development environment and researching the listed open-source projects.

Create an actionable milestone plan and divide work among available agents.

Then implement the first working end-to-end vertical slice.

Do not stop after generating an architecture document or scaffolding a repository.

Continue iteratively through development, integration, testing, benchmarking, and refinement within the available execution and resource limits.

At the end of each major milestone, report:

- What was implemented.
- What was actually tested.
- Which upstream projects were reused.
- Current limitations.
- Measured performance.
- Outstanding correctness concerns.
- The next highest-value development task.

If a particular implementation is blocked, investigate alternatives and continue with independent work where possible.

Be honest about failed tests, unsupported behavior, uncertain assumptions, and incomplete features.

Optimize for the probability of discovering genuine record-breaking contraptions per unit of computation and development effort.

The long-term goal is an autonomous computational redstone researcher that can discover new mechanisms, improve existing records, and potentially establish mathematical bounds on what is possible within vanilla Minecraft.

Begin implementation now.