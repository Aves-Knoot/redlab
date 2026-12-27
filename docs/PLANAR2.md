# Sharing signals on the exchange

**Eleven of twelve piston sites have an internal drive in this diagnostic arrangement.** One extra observer at (7,3) reaches the final site, so the test occupies **8×7×1 = 56**. The 7×7 stone mechanism and all twelve open frame cells fit in the original plane. The controller is artificial and the 55-volume target remains open.

[Search](../research/planar2/search.py) · [18 stages](../research/planar2/drive.json) · [12 stages](../research/planar2/compact.json) · [All trials](../research/planar2/report.json)

## What changed

The [first search](PLANAR.md) found ten compatible addresses in a 7×7 exchange. This experiment rotates the core, changes the corner banks to mask 12 and reorders the motions. Four outputs at (2,0), (0,1), (0,5) and (2,6) share an on/off schedule for five bank sites. The sixth site uses a separate schedule at (5,6). One output at (0,5) reaches both (0,4) and (0,3) through direct power and quasi-connectivity. The auxiliary observer operates the corner at (6,2) together with the rear actuator at (6,3). The rear actuator also has its own internal drive at (6,5) for independent strokes.

The [Tickwright probe](../examples/planar_drive.rs) switches observer states programmatically. Natural interactions between observers remain enabled. The first bank transition itself starts a pusher pulse. The final bank transition occurs while the pusher is extended, followed by retrieval. A pulse during closure advances the center load one extra step. This is why independent single-site power predictions alone provide limited guidance.

The simulator matched every mechanical cell, head direction and observer state, checked for unexpected occupied cells and required no pending block ticks at every deadline. Three cycles began with extended bases and active outputs. The [external lever tests](PLANAR_DRIVES.md) measure a different rig. This new experiment covers one orientation at one origin, without vanilla, construction, reload or player-input certification.

## Fewer stages

The initial 18-stage sequence retains an open checkpoint after stage 13. Each round tests every adjacent pair of stages whose sources are disjoint, apart from merges that remove the open checkpoint. Retain the first merge that passes three complete cycles at eight ticks per stage and a one-tick drop pulse. Six merges leave 12 stages with opening after eight. The sequence has **eight distinct commanded waveforms across 11 outputs**. Identical commands still require separate physical connections. All eleven single-output command omissions failed.

Both schedules passed all tested intervals from 7 through 12 game ticks at both one- and two-tick drop pulses. Intervals 4–6 failed. The shortest successful compact test checks the complete open frame after 56 game ticks and the closed state at 84 game ticks from cycle start. These are deadlines. They do not establish first stable times or optimality.

## The remaining collision

Enumerating the sixteen cells outside the swept mechanism, each with four possible emission directions, exposes a conflict for the initial timing plan. Just before stage 6, the moving base at (5,3) needs (6,4) aimed west into (5,4). Before stage 12 the corner base at (6,2) needs (6,4) aimed down into (6,3). Both rely on quasi-connectivity. Each is the only direction and cell found for its phase by the local power model, even allowing occupied output slots to be reassigned. The harness uses the westward path and adds the (7,3) output for the corner. All 18 substitutions moving that auxiliary output to a free internal site while keeping the other ten fixed failed. This test leaves moving sources, nondirectional sources and other schedules open.

## Reproduce

Run from the repository root with Python 3.12 or newer and a fresh directory. The generator uses the existing Rust probe in bounded batches.

```sh
cargo build --release --locked -j 1 --example planar_drive
python3 -B research/planar2/search.py .runs/planar2
python3 -B -m unittest discover -s research/planar2
target/release/examples/planar_drive < research/planar2/compact.json
```
