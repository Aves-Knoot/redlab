# Timing tests for the 7×7 stone exchange

**The 7×7 movement works with twelve external controls.** Eight Java 26.3 trials each completed three open-close cycles. All 24 openings left nine empty cells and twelve stone frame blocks in the piston plane. All 24 closures restored the entire starting grid. These tests used a **7×7×3 rig**, volume 147, with three layers for the supports, levers and mechanism. A 49-volume automatic door remains an open problem.

[Mechanical sequence](../research/planar/exchange.json) · [Test driver](../research/drives/rig.py) · [Measurements](../research/drives/rig.json) · [Java traces and fixtures](../evidence/planar-rig.zip)

## Why the extra controls matter

The [mechanical search](PLANAR.md) identified 12 places where pistons need power. The moving piston changes position, so a site count can exceed the piston count. Only ten sites had compatible outputs inside the plane in the best tested allocation. To test the motions independently of the wiring, we put a south-facing wall lever behind every site with stone backing in a third layer. Neither the backing nor the levers entered the 3×3 passage. The rig uses the pre-extended starting state and native lever-use actions. It performs 38 uses per cycle, sometimes several on the same tick. A player build, a single input and the surrounding hallway are untested.

The six outer switches turn off from top to bottom on one tick, and turn on from bottom to top on one tick at the end. They count as two stages. The twenty intermediate stages include six short pulses to release blocks. Requiring the switch order avoids assuming simultaneous piston motions have no side effects. We test every block, including head orientation and each lever and support, at every stage deadline. The opening check also requires an unobstructed passage and agreement with the native collision test. This checks the frame in the mechanism plane only.

| Ticks per stage | Pulse ticks | Open checkpoint | Closed checkpoint | Stages settled on time | Complete cycles |
|---:|---:|---:|---:|---:|---:|
| 4 | 1 | 68 | 88 | 132/132 | 6/6 |
| 4 | 2 | 68 | 88 | 96/132 | 6/6 |
| 6 | 1 | 102 | 132 | 132/132 | 6/6 |
| 6 | 2 | 102 | 132 | 132/132 | 6/6 |

Times are scheduled observations in game ticks from the cycle start. The rig begins closed. Two positions, (0,100,0) and (15,100,−1), were tested in one orientation. Tickwright agreed with all 89,688 ordered Java events and all tick-by-tick piston drive masks. In the 4/2 case the west-facing piston at (6,5,2) begins its first retraction on tick 7. It is still moving at the tick 8 deadline and returns to its base state on tick 9. All six pulse deadlines per cycle were late under that schedule. Keep this case as a timing regression. A test that checked only the endpoints would miss it.

## Separate in-plane power experiment

For the [8×7 stack and 7×7 slider](PLANAR.md), we enumerated alternative directional outputs inside the plane, keeping the slider's two shared pairs fixed. The [Rust experiment](../examples/planar_drive.rs) drives observer states directly with output notifications. Natural interactions with the other observers remain enabled. This is an artificial simulator experiment to test power delivery. It supplies no circuit for producing those signals.

- Four of 56 stack assignments (indices 1, 17, 29 and 45) matched every intermediate grid over three cycles at each of 4, 6 and 10 game ticks per stage. The other assignments failed at stage 4 or 9.
- All eight slider assignments failed by stage 6 at the same three intervals and both pulse lengths. Even a working assignment would still have the 11/12 frame issue.
- The [results](../research/drives/outputs.json) list each assignment as source x, source y, target x, target y in the order of the bases in the witness's options. The exchange is excluded from this screen because it lacks two dedicated outputs. Shared control, moving sources and different schedules may change that result.

## Reproduce

Run at the repository root. Choose fresh directories. Offline replay regenerates each fixture, compares the archived Java result with fresh Tickwright output and checks the report against the saved measurements.

```sh
cargo build --release --locked --examples
python3 -B -m unittest discover -s research/drives
python3 research/drives/probe.py
python3 research/drives/rig.py .runs/rig-check --replay evidence/planar-rig.zip
```

For a fresh Java capture, use the [server prerequisites](CONTROLS.md) and run the command below. The probe checks the starting blocks, entity counts, collision and idle state. The fixture supplies every lever use. There are no direct block writes by the driver after setup.

```sh
python3 research/drives/rig.py .runs/rig-live --archive .runs/rig-live.zip
```
