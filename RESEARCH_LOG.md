# Research log

## 2026-12-27 UTC · First differential experiment

The initial machine had Xcode tools and Python but no usable Java or Rust compiler on PATH. Installed verified Rust 1.101.0 and Temurin 25 privately. Four worktrees split simulator comparison, synthesis resources, mathematical probes and record curation. See [solver limitations](docs/SOLVERS.md), [secondary projects](docs/SEARCH.md) and [record ambiguities](docs/RECORDS.md).

The first concurrent Java capture failed to load PotentSulfurBlock. A second process was extracting jars over the live classpath. The class was present in the complete jar. Changed preparation to stage private files and atomically install a versioned directory. A new GameTest run passed.

The [unmodified Nucleation switch](fixtures/nucleation/README.md) matched all 40 behavioral checks over 80 ticks in both backends. All 1,691 events agreed in order. Wire A and wire B were both off after two ticks and B was on after three. The imported artifact uses a metadata chest. Trace fixtures reduce its books to stacks and do not validate book content. The original schematic is preserved. See [captured evidence](evidence/imported-switch.zip).

A second experiment placed the five active components onto the existing foundation. The 16 runs matched on 45 samples each, including the expected wire power. Reviewing placement events exposed an initial wire shape difference. B was placed as a cross, whereas the saved schematic has a dot. The pinned engine does not handle manually toggling dust with an empty hand. We added a regression requiring every in-box initial block and supplied property after construction. The unmodified source fails strict construction. The [separate cross variant](fixtures/switch_cross.json) represents the actual placement sequence and is credited to Nucleation. Neither experiment demonstrates a record, player pathfinding or reload stability.

**Milestone 1 accepted for the switch pipeline.** Exported the cross variant as Sponge, then loaded that file and placed the components. Both the simulator and Minecraft matched 81 checks in each of 16 trials. This covers four cycles at two positions, each with eight transforms. The [placed switch evidence](evidence/placed-switch.zip) contains 30,160 observed events in each backend. No event ordering divergence. Conversion tests for Sponge, Litematica and structure NBT exercised imported block states and behavior. Confirmed the wrong starting shape and a missing piston both fail. The primary dependency tests and narrow timings are in [the simulator review](docs/SIMULATORS.md).

**Milestone 2 accepted for a basic extender.** The search independently recovered a conventional direct lever mechanism with a swept volume of eight and six occupied blocks. The engine loaded no benchmark into this search. See the [construction notes](discoveries/extender/README.md), [complete evidence](evidence/extender.zip) and [benchmark](BENCHMARKS.md). All 16 Minecraft trials passed 152 assertions each. This is a rediscovery only. The rank is over a deliberately small palette with horizontal actuation and single-step wiring. Next, compare optimization against random sampling and simple local search using a known inefficient door.

## 2026-12-27 UTC · Optimization and counterexamples

**Milestone 3, partial.** The [2×2 study](discoveries/door-2x2/README.md) adapted the Schem-at benchmark to a common stone palette. Removing both side margins and four unused floor blocks reduced the operating box from 8×5×1 to 6×5×1 and the occupied count from 31 to 24. Both designs passed 12 cycles in 16 GameTest cases, covering 908 assertions per case on the [baseline](evidence/door-baseline.zip) and 898 on the [smaller build](evidence/door-2x2.zip). Each pair of ordered traces matched. The initial baseline wire specification checked power only. The final smaller schematic also specifies and checks horizontal wire connections. The smaller design passed the most stringent test. This improves a padded reference under local counting rules. No like-for-like current public benchmark has been matched.

[Four additional door probes](fixtures/doors/README.md) are manually designed, measured in air and distinct from the placed door. The direct three-piston control left stone in the aperture at tick 20 in eight of 16 configurations. The server and simulator agreed on every failure. A delay-1 repeater cleared the problem in these cases. Two different two-piston variants passed the same matrix with separate slime and honey loads. A new regression protects the timing difference. These trials do not justify treating reflections as equivalent, claiming a general timing fix or assuming compatibility with adjacent floors.

The primary simulator passed all checked-in conformance tests. Explicitly running Nucleation's skipped tests reproduced a tick-5 slime discrepancy. Treat its results on similar mechanisms cautiously. See [comparison and rerun steps](docs/SIMULATORS.md).

**Next experiments.** Validate reloads and changes in cadence on more than one circuit. Confirm the exact community category before comparing dimensions. Test whether the wiring heuristic generalizes to mechanically generated two- and three-piston layouts, including neighboring floor blocks. The current door search fixes the piston topology. The solver probes establish endpoint storage feasibility under restricted assumptions only. They do not synthesize 3×3 motion or wiring. No continuous record-hunting process is running.

## 2026-12-27 UTC · Comparison, persistence and generation

The [published benchmark replay](docs/DOOR_COMPARISON.md) confirmed the 30-volume door meets the same timing samples as the original 40-volume control. Both exercised 100-tick holds. The [20-block variant](discoveries/door-2x2/scaffold/README.md) ran with the supports removed, under a shorter protocol. The placed stepped-dust probe still disagreed with the requested initial wire shape, and the delayed three-piston layout needs an additional placement support. Keep pasted and placed evidence separate.

The [restart experiment](docs/RELOAD.md) restored the original extender and 30-volume door in both settled phases. The [logic study](docs/LOGIC.md) passed all four targets under 16 transforms and positions per build. The [mechanical column model](docs/THREE.md) produced 652 abstract cycles, none qualified as a wired 3×3 discovery. The [research amendments](GOAL_UPDATES.md) prioritize the paired-door test and two external 3×3 controls. Imported controls stay separate from generated candidates.

## 2026-12-27 UTC · Milestones 3 and 4

**Milestone 3 demonstrated on the public 2×2 behavior benchmark.** The 30-volume adaptation reproduces the original door's measured timing and hold conditions in [the paired comparison](docs/DOOR_COMPARISON.md). The [bounded strategy comparison](BENCHMARKS.md) records 32/32 wiring-priority runs hitting both minima against 12/32 random and 0/32 single-field. This is within a small, known design family. Trimming the floor yields a different operating contract and does not count toward the like-for-like result.

**Milestone 4 demonstrated for a restricted 2×3 family.** The [paired experiment](discoveries/paired-2x3/README.md) generated 121 pairs and found 15 serial witnesses. Its 128 routed trials produced eight passes after checking swept bounds and one selected finalist. Tickwright provided placement, simulation, formats and ordered capture. The headless Java 26.3 server matched the independently scored 32-case matrix and two settled reloads. The tested door has a permanent floor, two sticky pistons and different adhesive materials on opposite leaves. Its ordinary two-column geometry is a rediscovery. The search reached about 175 two-cycle screens per second on this machine. No independent record or seam classification follows. Next compare evolutionary and mechanical search under equal budgets and calibrate 3×3 power constraints against the [two external controls](docs/REDSTONEPEDIA.md). Sustained multi-category search and performance expansion remain open.

## 2026-12-27 UTC · Swept-volume regression

The [18-block 2×2 door](discoveries/paired-2x2/README.md) passed 384 complete cycles with clear space below its adhesive blocks. Restoring a permanent stone floor created an instructive false positive. All 802 expected samples matched, yet the first close pushed a floor block to x = −1. Both the simulator and vanilla agreed. The scorer now treats any observed non-air write outside the measured box as a hard failure even when all samples pass. For scaffold builds the temporary row also leaves the allowed box after warmup.

Replaying the original 128-candidate 2×3 prefix cut passes from 16 to eight. Replaying both 2×2 and 2×3 reproduced identical winning schematics and provenance. The [archive audit](scripts/check_bounds.py) initially examined 165,596 writes across 349 existing server traces without finding other escapes. The negative fixture lives separately. As with every trace check, the observed margin restricts what can be detected.

## 2026-12-27 UTC · Campaigns and imported controls

**Milestone 5 progress.** [Five-target campaigns](docs/CAMPAIGNS.md) now run unattended until a configured limit. Merging two 16,000-query campaigns and a 76,555-query edit sweep yielded 94,800 unique evaluations. None of the one- or two-cell edits improved either imported 3×3 reference under this screen. The sampled 3×3 targets reuse the [two imported controls](docs/CONTROLS.md). All 96 [repeater completion trials](docs/THREE.md#independent-java-replay) agreed with their own ordered predictions and maintained the original power timing. The [four-lever rig](docs/THREE.md) illustrates how much independent 3×3 work still needs a single physical controller.

The [search-policy pilot](docs/PAIRED_COMPARISON.md) found working halves that jammed when assembled. [128 Java captures](docs/COMPOSITION.md) confirmed the failure and one-block repair. The [free-air 2×3 door](discoveries/paired-2x3/air/README.md) passed automatic live promotion, an independent archive replay and two additional clean restarts. The smaller box reflects the missing floor. A new [vertical placement test](fixtures/vertical/README.md) passed, while powering two downward pistons from one control reached full extension but failed to retract the payload completely.

The controller uses fresh Tickwright levels and persistent evaluation workers. [CPU measurements](BENCHMARKS.md) cover bounded workloads. The next experiments should change mechanism topology, search an independent downward extender controller and test whether an unusual candidate is competitive under verified public rules. Sustained uncontended profiling, additional categories and fully independent compact 3×3 wiring remain open.

## 27 December 2026 · Double retraction and solid door controls

The [downward study](docs/EXTENDERS.md) replaced the failing short input with a folded delayed return path, immediate lower release and a lamp-observer pickup pulse. Of 440 candidates, 200 failed placement and 22 passed the two-cycle screen. The selected 15-block design passed 384 cycles on Minecraft. Its 30-cell operating box includes payload, travel and stimulus. The observerless public listing has an unresolved measurement contract.

Following the [updated priorities](GOAL_UPDATES.md), the [solid door comparison](docs/SOLID.md) matched the published 24-volume benchmark at 32 positions. The missing floor matters. Adding two plain stone walkway cells to the 30-volume parent produced a full open frame and kept the same timing. The next check is a fixed enclosed hallway with the external judge's hold schedule. The 3×3 search still needs an independent compact mechanism and wiring, alongside a wider search beyond restricted edits. None of these experiments establishes a record.

## 27 December 2026 · A one-lever 3×3 assembly

The [one-column study](docs/COLUMN.md) reconstructed 384 successful cycles across two input intervals on the official server. We adapted that actuator and its rear carrier, split the six upper stones across two drives and used three upward pistons for the floor. A separate full-width carrier attempt left a row open. In a two-carrier prototype the driven side closed and the other side stalled. Feeding both sides from a shared branch and adding a second delayed pulse path solved that failure in the [timing study](docs/THREE_GENERATOR.md). The independent assembly is much larger than the imported single-layer designs, and backing blocks are visible from one side. This is a mechanism test.

The [spatial comparison](docs/SPATIAL.md) kept the two imported designs separate. The bounce in the 56-volume design persisted across the transform matrix. The [hallway experiment](docs/HALLWAY.md) reproduced the published solid 2×2 result. The [trapdoor study](docs/TRAPDOORS.md) tested three different closure profiles. [Worker scaling](docs/PERFORMANCE.md) justified an eight-worker search option. The 100,000-query budget was reached under overlapping local jobs.

## 27 December 2026 · Full assembly and policy comparison

The [independent audit](docs/PLAIN_AUDIT.md) matched 4,849,376 ordered events and confirmed 384 cycles with stable closure at seven game ticks, a clear passage at eight after release and full reset at ten. Six backing blocks occupy the rear approach while closed. The [retrospective 3×3 policy test](docs/THREE_GENERATOR.md#which-selection-method-finds-a-working-timing) favored best-parent mutation over crossover and random sampling for the fixed box. Changing the actuator arrangement and depth is a separate problem. All three [hatch profiles](docs/TRAPDOORS.md) passed Java, including concurrent Compact captures. No world record is established.

## 27 December 2026 · Two 3×3 categories and a moving center

The [category review](docs/THREE_RECORDS.md) separates visible entities, location dependence and version compatibility across the published 55-volume variants. We prioritize the 3×3 size record. The strict project box includes all controls. The community measurement handles the input device separately. Moving the input of the imported 63 inside the footprint gave four apparent successes in 6,912 local combinations. All four relied on floating levers. A new survival check rejects them and retains the imported positive controls.

The [planar mechanics](docs/PLANAR.md) and [timed drive experiments](docs/PLANAR_DRIVES.md) isolated a complete single-plane stone motion with two routing gaps. The 12-lever exchange completed 24 Java cycles using extra control layers. The next challenge is to exploit shared signals or moving components in the plane. Keep the [one-lever variants](docs/FOLDED.md), [two-restart check](docs/THREE_RELOAD.md) and [negative tests](docs/NEGATIVE.md) separate from this experiment. No qualifying size record has been established.

## 27 December 2026 · Regular pulse train for the three-lever rig

The [single-layer diagnostics](research/folded/README.md) passed 64 Java cycles apiece. The [timing search](research/pulses/README.md) found six successful schedules with matching two-tick short pulses and a shared delay. The shortest passed 256 Java cycles at two command intervals. The command generator uses Boolean equations in software. Next test whether a physical observer reading the rear pulse produces both short front pulses at the intended times. Test the falling edge in particular. The three timed switches are still present, so the controller volume and the automatic-door comparison are unresolved.

## 27 December 2026 · One physical switch and a shared planar input

The regular rear pulse can drive both short front pulses through a note block, observer and repeater. The [physical assembly](docs/RELAY.md) folded from ten layers to six and accepted a full stone passage. All 128 enclosed cycles and eight additional restart cycles passed Java. The box costs 594 volume. The [one-plane study](docs/PLANAR3.md) separately removed the eleventh source beyond the 7×7 limit. All ten remaining sources fit, but four still require artificial state changes and the six levers are operated independently. Next test passive triggers for the bottom pusher and a common source for the four synchronized bank levers.

The [imported hallway tests](docs/THREE_HALL.md) isolated a failure at the 56-volume door's repeater input. Both historical controls worked in the hallway with their levers. The [cart](docs/CART.md) triggered a second piston reliably but never reset unaided. The two record categories remain open.

## 27 December 2026 · Passive pulses and shared bank power

The [route search and vanilla tests](docs/PASSIVE.md) removed direct writes to the bottom observer. Retiming the center stone allowed its neighbor to trigger it through ordinary motion. Three extra levers supplied the remaining artificial outputs in a second layer. Combining five pistons on one switch brought the test rig down to six levers. The [opposed-stack variant](docs/ALTERNATIVE.md) fits into two layers with eleven controls, five distinct command sequences and 36 correct Java cycles at the open and closed deadlines. The three suites together matched 549,480 ordered events. The three 2-layer control layouts remain externally timed and exceed the target volume.

The [cart experiments](docs/CART_RETURN.md) produced two geometries with automatic return after an initial small shift. Forty of 128 Java cases disagreed with the simulator. Do not trust the contested incline under a piston as a reusable relay. Keep the one-tick input and its pulse generator cost explicit. Next, test whether motion of the right-hand pistons can drive a second passive trigger, and whether the linked bank works from a practical initial construction.

## 2026-12-27 UTC · One layer and the remaining bank

The [exchange](docs/SINGLE.md) now operates in an 8×7×1 test rig with six scripted levers. A five-lever version uses two layers. In the [opposed mechanism](docs/THROUGH.md), timing the upper stack leaves one rear switch for the three right panels. The 54-cell subsystem omits those panels. Java 26.3 and Tickwright agreed across 32 new trials, 96 cycles including 12 partial-door cycles, 1,008 settled checks and 624,444 ordered events. Four archived captures replayed. These experiments still require a controller and ordinary construction tests.

## 2026-12-27 UTC · Full panel movement in 54 cells

The [fixed-piston handoff](docs/HANDOFF.md) puts all nine panels, a twelve-stone open frame, the test levers, supports and all observed block motion inside a 6×9×1 box. The route search connected 12 milestones in 33,344 simulated transitions. Physical tests separately used nine levers, six levers, then six with two pulses removed. Each schedule passed 18 Java cycles. All 368,280 ordered events and piston power masks matched Tickwright across the three captures. The shortest input list takes 46 clicks. Holding any one of its predecessor's six levers fixed failed in simulation. Seven cells remained untouched by the shorter schedule. Fit a reusable single-input controller and establish construction and reliability before comparing records.

## 2026-12-27 UTC · Three live switches in 54 cells

The [observer study](docs/COUPLED.md) replaced L in six ways. In a separate [upper search](docs/UPPER.md) H now controls the rear without R. A new Rust search explores one actual lever tick by tick, tracking moving payloads and scheduled events. It found a lower sequence that eliminates Z. The combined F, H and K timing passed 36 Java cycles. Together with the 72 lower-side cycles, Java and Tickwright matched 880,824 ordered events. These are externally scheduled experiments. Three single-switch omissions and all 201 two-click deletions failed at fixed timing. Of 2,200 one-input variations in simulation, 620 reached the opening test. None cleared all nine positions.

After one lever action the strongest tested single-input control briefly cleared five cells in Java, with four clear at tick 120 and two at 240. It was still moving. Three other controls also failed. Both origins matched the simulator on every one of the 45,978 events. Test selective vibration reception or a mechanical connection before treating a sculk pulse as a reusable controller.

## 2026-12-27 UTC · One click per transition

The [one-click experiments](docs/ONE_CLICK.md) separate partial openings from successful returns. A 9,600-layout search using the lower switch produced a six-cell opening in Java that failed to close. Moving the lever to the side and varying four circuit positions gave two reversible four-cell openings out of 672 trials. Both use wool above an observer and a sculk sensor. Replacing wool with stone sustained feedback. The two Java captures matched 159,036 events and all power masks. Five cells still obstruct the repeatable partial openings. No record candidate.

## 2026-12-27 UTC · Seven reversible panels and an unintended input

The [shared sensor circuit](docs/FORKED.md) moved six panels, then seven, with two clicks per cycle. Both the direct lever and repeater setups passed the partial return test at two origins. The full aperture stayed blocked. The fixed seven-panel mechanism never emptied two middle positions across 15,552 reachable grids in serialized mechanics. Restoring both rear pistons in 4,224 lower circuit variants yielded no five-cell opening with three correct returns. A separate lever three blocks behind the sensor opened the bottom row unintentionally. Wool blocked this path outside the box. Both Java suites together matched 136,484 events. Keep both reach and unintended activation as rejection tests.

## 2026-12-27 UTC · Reusing one lower sequence

The [paired search](docs/SWAP.md) found one 18-toggle sequence that exchanges the lower states in either direction. A ten-toggle option changes two delays. Both passed 12 full Java cycles each with the original upper program. All 341,136 ordered events agreed. External timing and three levers still disqualify this rig. The [separate upper mechanism](docs/REACH.md) clears the center using one lever with 11 opening clicks and three closing clicks. Eight setup ticks worked at both origins. One setup tick missed the first opening at both origins despite passing every later endpoint. The simulator matched the failure and all 83,258 events. Preserve first-cycle checks and resolve the clash between the correction piston and lower stack before combining mechanisms.

## 2026-12-27 UTC · Lower programs on a repeater

The [repeater trials](docs/CADENCE.md) drove the lower section entirely on whole redstone tick intervals. The full rig completed 36 Java cycles with 576,228 matching events. The simplest gap set uses two and four game ticks. All three programs failed their first simulated opening with a lever substituted for the repeater. A further 4,551 periodic programs gave three lower openings and no same-pattern resets. Changing starting phase and duration failed all 195 reset attempts. All three openings worked with a separate closing program in simulation. The test input adds a seventh column and all three switches remain scripted. Do not treat it as a size improvement.

## 2026-12-27 UTC · Two simultaneous levers and a delayed piston event

A [synchronized search](docs/TANDEM.md) lets H and K switch together with opposite starting polarities. Retiming F removed all same-tick conflicts with those switches. The unchanged 6×9×1 rig passed 24 complete Java cycles with 299,064 matching events. At the shorter interval the open and reset deadlines moved from 80 and 123 to 48 and 88. The program still needs 52 lever clicks per cycle. No one-signal solution emerged from 42 fixed-delay searches. A lower-only transient at tick 28 led to a new check that advances a copy before accepting a target. Motion resumed on the following tick despite an empty scheduled block tick list.

## 2026-12-27 UTC · Two-cart pressure plate

The [gold plate experiment](docs/PLATE.md) establishes automatic stepped output from one action, followed by a second action for reset. Java produced strength 1 after seven ticks and strength 2 after seventeen in 56 five-cycle trials. The other 48 controls exposed timing, alignment and feedback failures. Tickwright could reproduce the operation after substituting seated carts for the curved-rail placement sequence. Direct setup was unsupported in 96 fixtures and disagreed in four others. The core needs 3×4×2 clearance including the carts. Reloads and integration into a single layer remain open.

## 2026-12-27 UTC · Opposing floor pistons

The [7×7×1 rig](docs/SHUTTLE.md) moves three floor stones sideways with ordinary pistons. An obsidian stop keeps the lower lever in place. The [Java trials](evidence/exchange-shuttle.zip) cleared all nine cells and returned to the initial grid in 12 cycles with 75,720 matching events. None of the 46 same-lever pair deletions passed simulation. Two ceiling controls can share timing in simulation. Physical routing, external vibration rejection and one-action operation remain open. The rig requires five levers.

## 2026-12-27 UTC · Eight panels on one lever and a separate center transfer

The [perimeter tests](docs/PERIMETER.md) show that the two lower pulse paths can share their first edge and stagger their next edges. A lamp and dropper pair operates eight panels and restores the full grid from two clicks per cycle. The passage remains blocked by the center stone. Java and Tickwright agreed on 181,212 events across 20 fixtures. A separate breadth-first search found a sliding floor piston that reaches the center. Its upper lever drives five panels and six external levers complete the sequence. Twelve Java cycles matched every stage, including 12 walkable openings and 12 exact resets. The full rig measures 7×8×3.

## 2026-12-27 UTC · Observer feedback for the center

The [moving piston experiment](docs/GLIDE.md) removed one side piston and used three observers to trigger the center pull from the floor piston. The mechanism and its five test levers now fit in a single 7×9 plane. All 12 Java cycles opened and reset, with matching simulator traces over 92,880 events. The input script still needs 32 clicks to open and six to close. The next routing problem is to generate those movements from the two input edges while shrinking the box.

## 2026-12-27 UTC · Two controls for the sliding piston layout

[Observer feedback and a two-torch ceiling input](docs/CASCADE.md) reduced the sliding piston rig from five switches to three and then two, without vibration sensors. The two-switch rig passed 12 Java cycles. Replaying a timed signal at both levers closed it in 24 additional cycles. None of the 40 bounded searches reproduced the five tested opening segments with those same delays. Across all three experiments Java and Tickwright matched on 835,869 events. The rig measures 7×9×1 and lacks a single-action controller.

## 2026-12-27 UTC · Two observer outputs from a single roof sensor

The [54-cell trial](docs/PITCH.md) transfers pulses from the lower mechanism to four upper pistons through a sensor and two observers. Of 1,024 simulator layouts, 32 cleared eight cells and reset. Two layouts passed 36 partial Java cycles in total. The shorter cycle uses one lever 16 times. The stone at (1,4) stays in the passage and (3,6) stays empty. A single click cleared two or six cells depending on sensor type. An unrelated lever triggered four panels. The 24 fixtures matched the simulator over 768,068 ordered events. Recovering the upper double stroke and generating the lower timing from a single action remain open.

## 2026-12-27 UTC · A reversible timing sequence for the ceiling and floor

The [combined mechanism](docs/CROSSFEED.md) uses four levers in 7×8×1. A single ceiling input now handles the left bank. Stone can replace an observer in the two-piston ceiling. The initial schedule took 30 clicks per cycle across 36 vanilla cycles. A search with the right-side and ceiling clicks fixed missed all 30 floor timing trials on opening. Shifting those other clicks yielded twelve passing programs in 1,376 tries. One schedule also allows the ceiling to follow the floor by two ticks and the second floor input to follow the ceiling by ten. The order reverses for closure. Tests of the shared schedules added 48 cycles. Across all 84 cycles Java and Tickwright agreed on 679,296 ordered events and the power samples. The shared timing still needs a physical circuit, an independent right-side program and two vibration sensors. No single-action or record result.

## 2026-12-27 UTC · A physical connection between the floor and ceiling

The [floor sensor and two delay lines](docs/VALVE.md) reduced four controls to three and then two. The rear line occupies a 7×9×3 box. Routing around the left side reduced this to 9×10×1. A dropper under the top wire fired early. A note block fixed the closure. The final repeater changed 29 game ticks after every floor click in the two-lever tests. A search of 9,572 one-layer trials found timing that reuses the first three right-side pulses in both directions. None of 4,471 attempts to share the first floor click as well passed. Sixteen additional bounded searches for a shorter closure missed after 313,706 state transitions. Across four experiments Java 26.3 and Tickwright matched on 1,291,680 ordered events over 96 cycles. The single-layer rig still needs 22 scripted uses per cycle. Test a physical pulse generator next and check which input vibrations the sensors require.

## 2026-12-27 UTC · One action per transition on the sliding floor

The [sequencer](docs/SEQUENCER.md) turns one lever change into a three-pulse sequence, a delayed floor signal and four longer timers that only fire on opening. The intermediate designs passed 48 Java cycles. Eight of 1,125 candidate schedules closed automatically and survived three simulation cycles. The 24×10×29 one-lever build passed twelve Java cycles. Rerouting the third pulse freed three wall cells and adding a stone passage passed six more. The three deliberately unrelated lever uses each displaced a panel. Across the positive and negative fixtures all 3,002,121 ordered events and the power samples agreed. The export contains 1,034 occupied positions. Size, vibration sensitivity, placement, reloads, visibility, player input and repeater input remain barriers to qualification. Keep the oversized controller as a positive timing control while pursuing a much shorter sequence and a vibration-independent floor in the compact geometries.

## 2026-12-27 UTC · Shared ceiling control

The [sensor-free corner rig](docs/CORNER.md) used five switches. A [wired roof and two observer layouts](docs/CANOPY.md) each reduced this to four. The observers keep the mechanism inside 7×7×1 between two external levers. A single ceiling action per transition works in both observer variants when the floor release follows six ticks later on opening. All three layouts completed 36 Java cycles in total, with exact agreement on 225,636 ordered events. Archived traces replayed successfully. An exploratory observer substitution for the floor lever failed to produce a working opening and left 768 simulator errors ungraded. The best complete cycle here uses 22 manual clicks. The single-input requirement remains open at this size.

## 2026-12-27 UTC · A vibration-independent floor and ceiling

The [three-lever floor relay and two-lever follow-ups](docs/INTERLOCK.md) replaced the floor switch with a 15-tick observer path and an obsidian stop. In one earlier missing-output case the floor displaced the lever support on tick 11. The remaining earlier errors stay ungraded. A bulb, comparator and torch tower now send the floor input to the ceiling nine ticks later. Paired observers generate the right-side pulses. This reduces 22 timed clicks to ten, increasing the full rig from 7×9×1 to 11×9×1. The 860-trial simulator screen separately retains 56 out-of-box results. Four Java experiments matched 665,280 ordered events across 60 cycles. Twenty-four cycles included stone or quartz walls and an electrically isolated test lever. The 48 disturbances produced no door-layer writes during the observed intervals. Three schematic formats round-tripped with exact states. The mechanism still needs two independently scheduled controls. The next question is whether the opening's regular 20-tick right-hand spacing can share a small generator with the four- and six-tick closing gaps or whether the movement of the right bank itself can supply those changes.

## 2026-12-27 UTC · Narrower relay and uniform side pulses

The [eight-wide rig](docs/RISER8.md) uses a copper bulb and comparator to preserve the six-tick difference between ceiling and floor signals. Both schedules passed 12 Java cycles each with matching simulator traces across 245,232 ordered events. The shorter one clears the collision check 37 ticks earlier in the first trial. Both need 16 uses of two levers. The 6,721 simulator trials include 532 out-of-bounds outcomes and a closed initialization failure. All 62 successful closing schedules in this grid needed a four-tick first gap. None of the 106 attempts to share one of two side pulse patterns passed. An exploratory nine-wide observer arrangement also went outside the box. A useful next step is to test a local source for the extra early closing pulse.

## 2026-12-27 UTC · One-click closure and hidden floor errors

The [roof observers and single-lever experiment](docs/CROWN.md) provide two new complete timed cycles and a failed automatic opening. The 8×9×1 rig now uses ten clicks. Reversing the roof signal removes a column at the cost of two additional upper clicks. Six of 153 inserted pairs passed the 7×9×1 simulator screen. In Java the two rigs passed 48 cycles across two hallway materials. A separate 12×10×4 automatic circuit closes from one click. A five-observer path supplies a pulse four game ticks after the first side pulse. Removing that path preserves the nine closed panels but misplaces a piston and stone at three positions. One lever release leaves three stones in the passage with the pulse and four without. All 607,054 Java events across the positive and negative cases matched the simulator. Next compare release-specific delays and repeated floor pulses against the complete opening without changing the tested closing sequence.

## 2026-12-27 UTC · Automatic reopening from a single lever

The [release controller](docs/RELEASE.md) supplies the missing floor and upper pulses with pairs of delayed comparator inputs. The first 27×9×17 build completed twelve Java cycles. Reading the first comparator from below eliminated the extra side timer. Moving the floor staircase shortened the build to 24×9×13. The [exported version](discoveries/three-release/README.md) completed 36 cycles including disturbance and external repeater tests. All 2,597,172 events across the two builds matched the simulator. The 24 isolated lever operations had no observed effect on the door. Repeater input delayed all checked signals by two ticks. Of 243 physical timing assignments, twelve passed in simulation. All retained the same relative starts of the three release pulses. The 119 repeaters are the clearest remaining cost. Test whether delayed signals can share paths and whether local block changes can supply the same offsets. Exact-state installation, restart, construction, visibility and size remain open issues.

## 2026-12-27 UTC · Two comparators and a shared opening pulse

The [shared timer](docs/SHARED.md) cut six layers of depth and 59 repeaters. All 36 Java cycles passed with matching simulator traces across 1,825,464 events. The repeater now occupies the lever's attachment face. The 24 unrelated switch activations caused no further writes during the observation windows. Of 256 simulated delay settings, 32 passed, 220 missed the opening and four left the test box. Removing the short branch gave nine further simulated successes in 64 attempts. All nine sent the same opening pulse to both banks with the upper bank one redstone tick behind. Test whether the mechanism itself can supply that offset while preserving simultaneous steady signals. A 24×9×7 box remains too large. Exact-state placement, restarts, orientation and visibility still need testing.

## 2026-12-27 UTC · Piston feedback and four-stone floor

The [side bank experiment](docs/FERRY.md) uses a change of the middle piston to send power down to the floor. The 54-cell one-lever rig moves seven panels and resets without vibration sensors. The wall and repeater versions both passed on a note block. The two-lever variant moved eight panels after retiming the side bank. None of 1,000 wiring variants reached that target with the unmodified upper schedule. Of 861 pairs of extra actions, seven passed and 99 went outside the box.

The revised floor moves a fourth stone into the right frame and uses the side bank to move two stones back during closure. Removing that observer preserved opening but broke closure at both test spacings. Six- and seven-switch versions completed 48 full cycles in Java. All 645,552 events across these and the 48 partial cycles matched the simulator. Only the lever at (2,2,0) and its support occupy the second layer. Those two cells double the full volume and the switch interferes with the hallway. Next test how to power the moving front piston at both heights without that switch. Retain the earlier three-switch 54-cell design as a control. None of the new tests meets the single-action full-door requirement.

## 2026-12-27 UTC · Fourth panel overhead

Moving one panel into the ceiling restored the single-layer mechanism and freed the hallway. Both [overhead storage rigs](docs/LOFT.md) passed all 48 Java cycles combined. The simulator agreed on 861,240 ordered events. Replacing the fourth lever with dust worked after searching from a four-panel intermediate row. Both programs take 46 clicks. The lower observer produces a repeatable pulse stream, but removing its output in simulation preserved the motion. Removing the separate floor input failed on the first opening. A qualifying one-input design still needs an internal source of the floor and ceiling timings. The earlier 34-click layout remains the better three-switch reference by interaction count.
