# Sharing the last power position in the 7×7 exchange

**All twelve actuator sites now respond from ten positions inside one plane in Tickwright.** Six positions use levers. Four are still observer outputs whose states the test harness forces directly. The 49 cells describe the test area only. The experiment supplies neither a controller nor a valid world-record candidate.

[Timing search](../research/planar3/search.py) · [Replay](../research/planar3/drive.json) · [Results and failed controls](../research/planar3/report.json)

## How the shared position works

The [preceding experiment](PLANAR2.md) needed a second source beyond the right edge because one directional observer at (6,4) could not supply two different directions. The current experiment replaces that observer with a lever hanging from the observer at (6,5). The lever can send power to several neighbors. That makes it possible to operate both phases from the same cell, provided the piston in motion reaches the right position as power changes.

The test starts from the 18-stage exchange. Remove (7,3), redirect its commands to (6,4), then vary five parameters. Up to three bank changes can be delayed from stage 1 to stage 8, yielding eight masks. Stage 5 runs for 2–8 game ticks, stage 6 for 1, 2, 3, 4, 5 or 8, and stage 7 for 1–8. An optional extra pulse at (6,5) runs during stage 6. Other stages last eight ticks.

Of **5,376 trials**, 5,304 failed at the first open deadline. The remaining 72 reached the full open grid after stage 13 and exact closed reset after stage 18 for three cycles. Every pass used a two-tick stage 5. Half succeeded without the extra pulse. The reference keeps all four initial bank changes at stage 1 and uses 2, 2 and 5 ticks without the extra pulse. The opening deadline is tick 89 and the cycle ends at tick 129. Earlier completion is possible.

## What still needs wiring

With the shared lever in place, we tried alternate lever mounts at each remaining site, adding a stone support only where the original grids and ports left free space. Five more sites each admitted two mounts. All 32 combinations of those choices passed. The saved example uses six levers, four programmatically controlled observers and three full cycles. The four left and corner levers at (2,0), (0,1), (0,5) and (2,6) share identical commands. Joining those signals without obstructing motion remains open.

| Forced observer | First failed stage if its commands are omitted |
|---|---:|
| (5,6) | 12 |
| (4,0) | 7 |
| (6,0) | 2 |
| (6,5) | 4 |

Each scored stage checks the full grid and requires an empty scheduled block tick queue. The saved replay passed 48 of 48 scored stages. Stages 5 and 6 are in motion and intentionally have no settled-state requirement. Scoring every stage fails at stage 5 with moving piston states. At each tick boundary, every occupied block must stay within the 7×7 plane. Lever supports are checked at initialization and use. The harness starts with extended bases and preset power. It does not demonstrate item placement, single-input operation, arbitrary sub-tick bounds, visibility from all angles, server behavior or persistence.

## Reproduce

Use Python 3.12+ and a new destination from the repository root.

```sh
cargo build --release --locked --example planar_drive
python3 -B research/planar3/search.py .runs/planar3
cmp .runs/planar3/drive.json research/planar3/drive.json
cmp .runs/planar3/report.json research/planar3/report.json
python3 -B -m unittest discover -s research/planar3
```
