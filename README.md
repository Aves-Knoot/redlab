# Redlab

A Rust command-line laboratory for Minecraft Java 26.3 redstone. The [working goal](REDSTONE_GOAL.md) includes [research updates](GOAL_UPDATES.md) alongside the [original brief](originals/REDSTONE_GOAL.md). [Architecture](ARCHITECTURE.md) describes the milestone gates.

The **primary target** is a smaller fully seamless 3×3 piston door. The [benchmark register](docs/RECORDS.md) tracks two separate comparisons. We are searching for volume 55 or less without auxiliary entities and 54 or less with entities allowed. Both thresholds are provisional.

The [three-layer controller](docs/THIN.md) runs a full 3×3 with **one click to close and one to open**. The [22×9×3 export](discoveries/three-thin/README.md) passed 24 Java cycles. Extended hallway versions passed another 36, including repeater and disturbance tests. Its 594 cells remain well above both targets.

The [overhead storage experiment](docs/LOFT.md) clears all nine panels in 6×9×1 with a stone or quartz hallway. The three-switch version needs 46 scripted clicks per cycle. A side observer detects the moving pistons, but the floor still needs its own input.

The [side piston relay](docs/FERRY.md) moves seven panels from one click in 6×9×1 without vibration sensors. The related four-stone floor clears all nine in Java 26.3 with six scripted controls. One lever and its support extend the test box to 6×9×2.

The [shared timer](docs/SHARED.md) cuts the single-lever door from 24×9×13 to **24×9×7**. The [seven-layer schematic](discoveries/three-shared/README.md) passed 36 cycles in Java 26.3, including repeater input through the original lever face. Its 1,512-cell box remains far above the size target.

The [sensor-free 3×3 door](docs/RELEASE.md) opens and closes with a single lever. Its [downloadable build](discoveries/three-release/README.md) passed 36 Java cycles across direct, disturbance and repeater trials. The 24×9×13 controller and door remain well above the size target.

The [earlier sliding-floor door runs on one lever](docs/SEQUENCER.md). The [downloadable version with stone walls](discoveries/three-sequencer/README.md) passed six cycles in Java 26.3. The controller occupies a 24×10×29 box with the door. In three tests, an unconnected lever dislodged a closed panel. This build is experimental and well above record size.

An earlier [sensor-free single-lever experiment](docs/CROWN.md) closes all nine panels in one click. Three panels block the passage on release. A pair of smaller rigs completed 48 Java cycles with scripted inputs. The 7×9×1 version needs twelve clicks per cycle, and the 8×9×1 version needs ten.

A [narrower two-lever relay](docs/RISER8.md) fits in 8×9×1. It passed 24 cycles in Java with scripted input. The shorter schedule uses three two-tick side pulses in each direction. The pulse spacing differs between opening and closing.

A [sensor-free two-lever design](docs/INTERLOCK.md) needs six clicks to open and four to close. Its 11×9×1 mechanism passed 24 Java cycles with stone and quartz hallways. Across 48 uses of an isolated test lever, the door remained unchanged during each observation window. Both the timing and size disqualify it.

The [one-click perimeter circuit](docs/PERIMETER.md) clears eight panels, fills the twelve frame positions and resets from a second click in Java. It uses no vibration sensors. The center stone still blocks the opening. A [separate sliding piston with observer feedback](docs/GLIDE.md) clears the ninth stone. The [two-switch version](docs/CASCADE.md) uses torches to filter short pulses and needs 40 scripted clicks per cycle. It passed 12 Java cycles at 7×9×1. Eight ways to copy the same closing signal to both switches passed another 24 cycles. Opening still needs independent signals in the tested layouts.

The [single-layer delay line](docs/VALVE.md) carries a floor signal to the ceiling and a sensor controls the left floor pistons. In a 9×10×1 test box the two remaining levers take 15 clicks to open and seven to close. Three pulses on the right are identical in both directions. The four related experiments passed 96 cycles in Java. The [larger controller](docs/SEQUENCER.md) supplies those timings.

The [combined ceiling and floor mechanism](docs/CROSSFEED.md) clears all nine cells. Three levers can follow the same sequence with delays of two and ten game ticks, reversing order to close. The fourth lever needs separate timing. The 7×8×1 rig still relies on scripted clicks. All three layouts and the timing experiments passed 84 Java cycles in total.

Two [sensor-free 7×7 mechanisms](docs/CANOPY.md) combine the left bank and ceiling under one switch. Both passed 12 Java cycles. The complete rigs occupy 7×9×1 with their test levers and require 22 clicks across four controls.

The [7×7×1 test rig](docs/SHUTTLE.md) fits the entire mechanism and all five test levers in 49 cells. It cleared the passage and reset in 12 Java cycles. Its 18 opening clicks and 10 closing clicks disqualify it under the [single-input rule](docs/THREE_RECORDS.md).

The [single-lever 54-cell rig](docs/PITCH.md) moves eight panels in ten clicks and resets in six. One click alone clears at most six panels. A nearby lever can trigger four.

The [6×9×1 test rig](docs/COUPLED.md) moves all nine panels and returns to its initial state in Java. A [two-lever version](docs/LISTEN.md) passed 12 Java cycles with 36 scripted clicks per cycle. A nearby switch can also trigger its vibration sensor and dislodge a panel. The original three-lever rig takes 34 clicks. [Moving both halves together](docs/TANDEM.md) reduces the input to two timing sequences on those three levers. It passed 24 Java cycles with 52 scripted clicks per cycle. A [second version](docs/SWAP.md) repeats the same lower sequence in both directions and takes 54 clicks per cycle. A [repeater experiment](docs/CADENCE.md) reduces the lower timing to two gap lengths but uses an extra column for the test input.

A [separate one-input layout](docs/FORKED.md) cleared seven spaces and reset with a lever or repeater. It cannot reach two middle stones in the serialized model, and an unrelated lever can trigger the bottom row. A [7×7 mechanism](docs/CORNER.md) with one test lever in an extra row uses 26 clicks across five levers. Its full 7×8×1 box has the same volume as the [earlier exchange](docs/SINGLE.md). The [separate one-lever door](docs/RELAY.md) passed 128 Java cycles in a stone hallway plus eight cycles across two restarts at 9×11×6. No qualifying record has been found.

The [imported 56-volume control](docs/THREE_HALL.md) lost power to two pistons when driven from the side. Moving the input to a stone above the center piston restored direct and repeater operation across 384 Java cycles. Counting that stone raises the volume to 63.

See also the [automatic minecart return and simulator discrepancy](docs/CART_RETURN.md), [single-layer two-cart relay](docs/PLATE_LAYER.md), [category review](docs/THREE_RECORDS.md) and [earlier 7×7 vanilla test with external controls](docs/PLANAR_DRIVES.md).

The [one-lever 3×3 prototype](docs/PLAIN_AUDIT.md) completed 384 cycles on Java 26.3. Its 7×9×4 box and exposed adhesive backing leave the compact, seamless challenge open. Read [how the search narrows candidates](docs/THREE_GENERATOR.md#which-selection-method-finds-a-working-timing).

The [downward double piston extender](docs/EXTENDERS.md) returned its payload in 384 Minecraft cycles. The [solid 2×2 comparison](docs/SOLID.md) matched a published 24-volume design and measured the cost of a permanent floor.

## Run a campaign

Use the [eight-worker configuration and parallel verification guide](docs/PERFORMANCE.md) for a four-core Intel Mac with eight hardware threads. Review [security and trusted inputs](SECURITY.md) before loading external files.

The [campaign guide](docs/CAMPAIGNS.md) explains limits, recovery, live verification and the comparison between guided and randomized search. A [22-block 2×3 variant](discoveries/paired-2x3/air/README.md) passed the server matrix and separate reloads with empty space below. No new record has been established.

```sh
./redlab campaign start .runs/mixed examples/campaign.json --batches 5
./redlab campaign progress .runs/mixed
./redlab campaign resume .runs/mixed
./redlab campaign best .runs/mixed
```

## Generate and verify a 2×3 door

The [two-piston build](discoveries/paired-2x3/README.md) closed in three game ticks and opened in one across 384 cycles on the official Java 26.3 server. See the build diagram, exports and test limits in the linked report. The desktop launcher and a player account are unnecessary for these checks.

```sh
./redlab synthesize examples/paired-2x3.json .runs/pair
./redlab verify .runs/pair/best/build.schem .runs/pair/best/interval-8.json .runs/verified --matrix
python3 scripts/paired_evidence.py
```

## Current experiments

- [Full stone 3×3 generator](docs/THREE_GENERATOR.md) and [one-lever column](docs/COLUMN.md)
- [Floor hatches](docs/TRAPDOORS.md), [enclosed hallway test](docs/HALLWAY.md) and [transformed 3×3 controls](docs/SPATIAL.md)

- [Vertical placements and failed retraction](fixtures/vertical/README.md)
- [Reproduced 3×3 controls](docs/CONTROLS.md) and [wiring recovery](docs/THREE.md#independent-java-replay)
- [Six paired search strategies](docs/PAIRED_COMPARISON.md) and [128 GameTest assembly trials](docs/COMPOSITION.md)
- [Prior AI work and what has been reproduced](docs/PRIOR_ART.md) and [imported 3×3 reference doors](docs/REDSTONEPEDIA.md)
- [An 18-block generated 2×2 door and moving-floor counterexample](discoveries/paired-2x2/README.md)
- [A 20-block 2×2 door with temporary supports](discoveries/door-2x2/scaffold/README.md)
- [Direct comparison with a public door](docs/DOOR_COMPARISON.md) and [reload tests](docs/RELOAD.md)
- [Logic synthesis](docs/LOGIC.md) with `./redlab logic-study .runs/logic`
- [Bounded 3×3 column search](docs/THREE.md) with separate motion and wiring checks

## Getting started on Intel macOS

Run commands in this directory. The launcher uses the toolchain on your PATH. Install the Xcode command line tools, stable Rust with Cargo (tested on 1.101.0), Python 3.12 or later, curl and a Java 25 JDK. Put java, javac and jar on PATH. The first build downloads pinned dependencies. Check [third-party terms](THIRD_PARTY.md) before running GameTest. The server jar is fetched from Mojang into a local cache (`.cache` by default, configurable via `REDLAB_CACHE`). No Minecraft client or network listener is needed.

```sh
./redlab --help
input=fixtures/nucleation/piston_switch.schem
./redlab import "$input"
./redlab validate "$input" fixtures/switch.json .runs/simulation
./redlab verify "$input" fixtures/switch.json .runs/server --matrix
./redlab export "$input" .runs/switch.litematic
./redlab bench "$input" fixtures/switch.json 100
```

Choose a fresh output directory for every experiment. The default trial runs at (0,100,0). The matrix repeats all eight orientations including reflections there and at (15,100,−1), spanning a chunk boundary. Review results.json, the fixture, both trace directories and capture.log. A command exits unsuccessfully on a failed check or disagreement. Build exports accept .schem, .litematic and .nbt. Retain the JSON protocol separately.

## Writing a behavioral test

See [switch.json](fixtures/switch.json). Coordinates use zero-based file indices in x,y,z order. Inputs are initially unpowered levers, clicked together at the start of each half-cycle. Checks are triples of elapsed game ticks, position and expected block state. Only listed properties are compared. Tick 1 is the end of the tick containing the click. The optional warmup interval and before checks run once. The scorer also rejects observed non-air writes outside the declared box at any tick. The temporary base row is allowed only through the construction warmup. Unobserved ticks and other operating conditions need additional tests. The 26.3 engine does not reproduce the historical version of an imported schematic.

## Independent checks

- [Research log](RESEARCH_LOG.md), [benchmarks](BENCHMARKS.md), [record evidence](docs/RECORDS.md), [solver experiments](docs/SOLVERS.md) and [search dependencies](docs/SEARCH.md).
- Run `python3 records/catalog.py check` and `python3 -B -m unittest discover -s records` to check the editable benchmark database.
- Run `cargo test --locked --release`, `cargo fmt --check` and `cargo clippy --locked --release --all-targets -- -D warnings` with Rust on PATH.
- Run `./redlab verify fixtures/switch_cross.json fixtures/switch_build.json .runs/rebuild --matrix` for construction. This uses item placements on the supplied stone base, tests each initial cell against all supplied properties, then performs normal lever clicks. The optional metadata chest is present throughout. A genuine survival build and world reload remain separate tests.
- Use `python3 scripts/archive.py .runs/rebuild .runs/rebuild.zip` to package successful verification logs, build, protocol, resolved fixtures, both traces and checksums. The archive script packages local evidence and assumes trusted input. It does not authenticate a record.

## Generate a mechanism

```sh
./redlab search examples/extender.json .runs/experiment
./redlab progress .runs/experiment
./redlab resume .runs/experiment
./redlab verify .runs/experiment/best.schem .runs/experiment/best.json .runs/proof --matrix
```

Each run consumes up to the configured evaluation and wall-clock budgets, checking time at batch boundaries. Resume gives another budget and continues at the last complete batch. A completed finite space stays complete. Use one writer per campaign. Inspect [a tested extender](discoveries/extender/README.md), [simulation and search rates](BENCHMARKS.md) and the [primary simulator review](docs/SIMULATORS.md).

## Door benchmark and evidence

```sh
./redlab door-study .runs/doors
./redlab verify .runs/doors/optimized/build.schem .runs/doors/optimized/protocol.json .runs/door-check --matrix
./scripts/check.sh
```

[Measured 2×2 reduction](discoveries/door-2x2/README.md) · [Directional failure cases](fixtures/doors/README.md) · [Verified extender](discoveries/extender/README.md) · [Research status](RESEARCH_LOG.md)

The check script exercises the release tests, Clippy, formatting, record validation, deterministic restart, and door study. Pass `--live` to also run the primary Minecraft cases in fresh worlds. The separate door probes include an expected failure, documented above.

The current campaigns synthesize two-column doors and edit imported 3×3 controls. Fully independent, single-input 3×3 synthesis, sustained thermal measurements and a verified current record comparison remain open. Runs are local. No experiment submits results to a leaderboard.
