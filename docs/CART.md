# One-cart detector relay on Java 26.3

**The one-tick relay works. It does not reset itself.** Across 21 trials with the cart left in place, the detector switched on during the first piston's push tick. The second piston extended one game tick later in every trial. Turning off the input and then pulsing it again never returned the cart or delivered a second output stroke. Keep this mechanism out of door candidates.

| Test | Cases | Detector and output | End state |
|---|---:|---|---|
| No cart | 21 | No signal or output stroke | Initial block grid restored |
| Cart left in place | 21 | Signal 15 on the push tick, output extends at +1 | Cart on rail, output extended |
| Cart discarded for diagnosis | 21 | Same rising edge, then signal 0 at next scheduled check | Output retracts, pushed stone still displaced |

The [hashed evidence](../research/cart/evidence.zip) contains the fixtures, Java and Tickwright traces, per-case scores and SHA-256 manifest. Java recorded 13,545 ticks and 23,413 ordered block events and updates. Tickwright matched all 18,898 entries in the 12,054 comparable ticks, including 7,539 end-of-tick cart observations. There is **no simulator comparison after manual removal**. The fixture language cannot express that intervention, so each affected prediction ends on the preceding tick. The 1,491 excluded ticks remain in the Java evidence.

## What the fixture measures

The [source layout](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/gadgets/entity-cart-detector.txt), [drive script](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/gadgets/entity-cart-detector.drive) and [reported behavior](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/tracks/entities/NOTES.md) come from Redstonepedia under its [MIT license](../records/redstonepedia/LICENSE). This is an imported mechanism. The separate [fixture generator](../research/cart/probe.py) adds controls and timing probes. It does not relax the main project's entity restrictions.

The first piston faces east at local (2, 1, 0). An empty minecart starts on stone with its center at (3.5, 1, 0.5). A detector rail occupies (4, 1, 0). A south-facing piston at (4, 1, 1) pushes the stone at (4, 1, 2). The observation box includes the output stone's destination. The track is one east-west detector rail with no adjacent rails.

For each offset *p* from 0 to 20 inclusive, the two cart cases summon one cart at the start of tick 1. All three cases receive a redstone block at (1, 1, 0) at the start of tick *T* = 5 + *p*. The block is removed at *T* + 106, then reapplied at +165 and removed at +177. Recording ends at +200. These are controlled test inputs. No survival construction or player input is demonstrated.

* **Activation.** The first piston acts in the block-event phase of *T*. The rail switches in the subsequent block-entity phase of the same tick. At that sample the cart center is (4.000000009536743, 1, 0.5). The output piston extends at *T* + 1. At that sample the cart center is (4.500000009536743, 1.0625, 0.5). The detector output toward the second piston is sampled directly each tick and checked against the recorded block states.
* **Hold.** While occupied, the rail schedules a check every 20 game ticks. Across retained trials the cart stayed on the rail through the second input. From *T* + 5 onward the measured position range and maximum sampled speed were both zero. Piston displacement can happen between samples even when sampled velocity is zero.
* **Manual removal.** Only in the third group, the harness discards the one cart intersecting the detector before the world tick at *T* + 120 + *p*. It adds no rail or block update. When removal coincides with the scheduled check the delay is zero. Removing the cart one tick after a check gives 19 more ticks of signal. All delays from 0 through 19 occurred. The second piston's retraction event occurs in the signal-off tick. This piston is non-sticky, so its payload stays at (4, 1, 3).
* **Scope.** The sweep covers all 20 phases relative to the rail timer. It varies input timing relative to creation, without controlling absolute world time. Each group sampled 11 distinct world-time residues modulo 20. Every run used origin (4, 100, 4), one chunk section, one orientation, the same construction order, at most one cart and only Java 26.3. Dependence on location, direction, creation order, another release or reload remains untested. There is no evidence of automatic return. No reload test was warranted for door use under that failed prerequisite.

## Repeat locally

The [driver](../research/cart/probe.py) compiles a temporary adaptation of the [pinned Tickwright harness](https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/harness/src/tickwright/harness/Capture.java) under its [MIT terms](../licenses/Tickwright-MIT.txt). It uses ordinary Java world ticks and the observation agent, recording cart IDs, position, motion, direct detector output, block writes and ordered piston events. It bypasses the upstream fixture mode that would reseed randomness, reset entity IDs or change game rules. Global numeric entity IDs are local to the server run. Cross-backend comparison uses per-case identity order and exact positions and velocities, requiring one consistent identity in each trace.

From the repository root, run the offline tests and replay with Python 3.12+ and the locked Rust dependencies. The tests include negative controls for drift, a changed cart ID, the wrong activation phase and a spurious signal.

```bash
python3 research/cart/test_cart.py
python3 research/cart/probe.py .runs/cart-replay --replay research/cart/evidence.zip
```

For a fresh bounded run use a new output directory and the [project Java toolchain](../THIRD_PARTY.md). The live test uses one JVM with two processors, a 1,400 MiB heap cap and a six-minute timeout. The local game cache and raw logs stay outside the evidence archive.

```bash
cargo fetch --locked
python3 research/cart/probe.py .runs/cart-live --archive .runs/cart-live.zip
```
