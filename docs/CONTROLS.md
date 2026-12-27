# Two imported 3×3 door controls on Java 26.3

**Both doors reproduced their reported sizes and timings across 32 offsets each.** The official Java server and Tickwright agreed on 1,099,485 ordered events and 88,736 piston drive readings. The 56-volume door briefly reblocks the opening. The 63-volume door showed no bounce. These are imported benchmarks from [Redstonepedia](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/LEADERBOARD.md). They contribute zero independent discoveries.

| Result | [e78k-h5-41b](../records/redstonepedia/56/source.txt) | [satwire-63b-49-49b](../records/redstonepedia/63/source.txt) |
|---|---:|---:|
| Source swept box, excluding lever position | 7×8×1 = 56 | 7×9×1 = 63 |
| Swept box with lever | 7×9×1 = 63 | 8×9×1 = 72 |
| Placed blocks, including lever | 41 | 49 |
| Occupied cells at rest, including 3 piston heads | 44 | 52 |
| Stable open / closed, game ticks from click | 36 / 19 | 15 / 15 |
| Idle open / closed, game ticks from click | 38 / 21 | 17 / 17 |
| Matching frame cells open / closed | 12 / 3 of 12 | 12 / 3 of 12 |
| Cycles with exact closed reset | 96 of 96 | 96 of 96 |
| Ordered events | 478,368 | 621,117 |
| Distinct relative event sequences | 5 | 11 |
| End-of-tick base readings, including rest | 56,896 | 31,840 |

In every 56-volume cycle, the passage clears on tick 28, blocks on tick 31, and clears for good on tick 36. The [source rules](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/docs/rules.md) allow this bounce. Stable time is the first tick from which the target predicate holds through the end of that half-cycle. The table gives the worst of three cycles at the first offset. All other offsets yielded identical times. Count the first world tick following a click as 1.

## What this establishes

* **Source protocol.** The [pinned inputs](../records/redstonepedia/manifest.json) retain the authors, revision, original bytes and [MIT terms](../records/redstonepedia/LICENSE). We reimplemented the applicable [judge checks](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/crates/piston-door/src/lib.rs#L1088-L1300) using a separate GameTest driver. We did not run Redstonepedia’s upstream judge or submit anything. The upstream code allows a repeat of an earlier closed state. Here each close restored the entire initial grid of block states, including the lever, in the captured five-block margin. This satisfies the stricter documented reset criterion. We compare block states, without asserting identity of internal clocks or arbitrary block entity data.
* **Project checks.** Both imported designs keep all nine door cells filled with the same plain material when closed. In each settled opening those cells are air and all 12 surrounding non-corner cells match the material. The 54 axial approach cells are air at rest and each endpoint. The recorded sweeps stay in one layer and include every occupied position, including supports. Each closed state shows piston heads in the surrounding ring and only three material matches. A stricter check requiring all 12 ring cells in both states fails for both designs. A no-bounce check rejects the 56-volume door.
* **Qualification remains open.** Neither the aperture check nor the open ring certifies the [full seamless category](RECORDS.md). The apparatus starts with three extended pistons, uses one orientation, clicks immediately after idle and measures entity counts at rest and endpoints. It does not certify ordinary construction, sufficiency of shorter input intervals, mirrors, rotations, reload behavior or absence of transient entities. The section 14 acceptance gate remains in force. No current record follows from these measurements.

## Setup and instrumentation

The [driver](../scripts/controls.py) validates source hashes and recomputes normalized layouts. The initial door corner is the exact [world offset](../records/redstonepedia/offsets.json). The local origin is that offset plus (−2, −3, 0). The powered lever is at local (3, 8, 0) on the 56 and (7, 8, 0) on the 63. Each first click unpowers it.

The [Java probe](../scripts/ControlProbe.java.in) follows the source [placement protocol](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/bridge/src/dev/vjeux/mctas/bridge/Sandbox.java). It pastes the full block states in x, y, z order with ordinary placement handlers and neighbor updates suppressed, recomputes wire shapes and issues a self update at each position. Every setup settled after one tick with unchanged block states. Native survival and random-tick tests found no problems. The probe uses the pinned Tickwright observation agent and changes only the test driver. All six stimuli are normal lever uses. No further direct writes occur during the measured experiment.

Idle requires empty scheduled block, fluid and block-event queues and no moving piston in the mechanism plus a two-block margin. Each wait is capped at 400 ticks. These controls contain no falling blocks or designed entities. Java samples native collision shapes and rejects moving pistons throughout the 3×3×7 passage. Tickwright independently reconstructs exact air from recorded writes at each tick. Those predicates agreed in these traces. Closing checks all nine exact material states. The [Rust adapter](../examples/control_trace.rs) uses the same setup through Tickwright's Level API and replays the exact Java click times. It independently computes states, powers, ordered events and door metrics. Java supplies the idle schedule.

**Setup regression.** With the same block order, Tickwright's standard fixture paste calls placement handlers. At the first offset an unclicked 63 produced 90 writes over 20 ticks. The first was a moving sticky piston at local (6, 4, 0) on tick 1. The 56 produced none. See `ordinary_paste` in the origin rows. Treating these as simple placement fixtures changes the experiment.

**Location regression.** Relative event order changed even though all sampled power histories were identical within each design. For example, on the 56 the first and second offsets diverge at entry 160 (zero-based), a tick-3 neighbor notification. Nine offsets on the 63 generated 18 extra queued events and three extra executed block events per trace. Both engines reproduced each variant.

## Reproduce and inspect

Run from the repository root with the [pinned toolchain](../THIRD_PARTY.md). Use fresh output paths. The offline replay requires Rust dependencies already fetched and Python 3.12+. It restores all Java observations and checks their original SHA-256 hashes, generates the click schedules, reruns Tickwright and compares the complete results.

```bash
python3 scripts/test_controls.py
python3 scripts/controls.py .runs/control-replay --replay evidence/controls.zip
```

A fresh Java capture requires Java 25 on PATH. It uses one headless JVM limited to two processors and a 1,400 MiB heap. The server is cached locally and hash-checked. See also the [terms](../THIRD_PARTY.md).

```bash
cargo fetch --locked
python3 scripts/controls.py .runs/controls-live --archive .runs/controls-live.zip
```

The [archive](../evidence/controls.zip) contains `results.json`, the filtered capture log, one unmodified Java trace per distinct relative body, and `representatives.json`. The replay restores the fixture name and world origin to recover the exact bytes for every offset. It writes all Java traces to `vanilla/`, instrumented Rust traces to `engine/` and click schedules to `timed/`. A failed comparison retains its first differing event or power frame. Missing cases leave verification incomplete.

For wiring research, inspect `vanilla/ctrl63_00@r0.json`. The first opening spans ticks 1–17 and closing spans 18–34. At each tick, including rest at 0, `probe.powers[t]` gives local rows `[x,y,z,mask]` for every stationary piston base. Bits 0–5 indicate adjacent power in down, up, north, south, west, east order, excluding the base's facing direction. Bit 6 checks the base itself from below. Bits 7–12 apply the same direction order above the base, excluding down, for quasi-connectivity. A nonzero mask means drive is present at the sample instant. The ordered event stream remains necessary to reason about shorter pulses or whether the piston received an update.
