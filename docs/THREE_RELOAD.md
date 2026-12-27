# The upright stone 3×3 after two restarts

The [assembled prototype](../discoveries/plain-3x3/layout.json) returned with **100 occupied cells closed** after the first restart and **93 occupied cells open** after the second. Both grids exactly matched their preceding Java endpoints and the Tickwright prediction. The 24 cycles retained the [independently audited timing](PLAIN_AUDIT.md) of 7 game ticks to close, 8 to clear the opening and both approaches, and 10 for the full open frame and exact resting grid. Count the click as tick 1.

The test used three successive Java 26.3 GameTest processes and one shared world directory. The mechanism starts at (15, 100, −1) with its temporary foundation at local y = 0. The 7×9×4 build above it crosses both the X = 16 and Z = 0 chunk boundaries. The tested orientation is r0.

| Process | Initial grid | Click interval | Lever uses | Final grid | Events | Checks per backend |
|---|---|---:|---:|---|---:|---:|
| Construct and save | 28 scaffold cells | 20 | 3 | Closed, 100 cells | 20,661 | 570 |
| Restart and finish the first 12 cycles | Closed, 100 cells | 20 | 21 | Open, 93 cells | 130,756 | 2,962 |
| Restart and run 12 more cycles | Open, 93 cells | 28 | 24 | Open, 93 cells | 145,848 | 3,252 |

All **297,265 ordered events** matched and all 6,784 checks passed per backend for the door. The [single-extender control](RELOAD.md) shared each process in a separate observation box. It added 5,103 matching events and 296 checks per backend. The three startup logs report 0, 124 and 149 persistent chunks respectively. Those are server-wide counts.

## Construction and persistence checks

The saved [schematic](../discoveries/plain-3x3/build.schem) supplied the target grid. The only preplaced door inputs were 28 stone foundation cells. The script checked 180 item placements against the schematic and construction supports. Of these, 87 were temporary stone blocks stacked under raised components. The remaining 93 stayed in the build. Two setup uses adjusted the intended repeaters to delay 2. They are separate from the lever uses in the table.

The driver removed the 87 temporary supports in reverse placement order, then all 28 foundation cells. The audit rejected extra placements, deletions of permanent components, missing or unexpected repeater interactions, and unplanned operating inputs. The entire grid was checked at tick 440 before the first lever use. No observed operating write reused the scaffold layer.

Each JVM flushed and closed the server. The restart fixtures have empty block lists and only lever uses. They read the actual saved world without rebuilding either device. At each restart, the observed block states had to equal both the previous endpoint and the simulated start state. The first simulation spans the closed restart uninterrupted. The second uses the [28-tick protocol](../discoveries/plain-3x3/interval-28.json) with simulated construction excluded from its comparison window. In both windows the audit aligns the tick origin and checks event ordering, game state and protocol scores.

## Reproduce

Use a release build of `redlab`, Python 3.12+ and fresh output directories. The [archive](../evidence/three-reload.zip) includes all six inputs and observations, filtered startup and shutdown logs, world-file digests and a SHA-256 manifest. It excludes the world and game binaries. The following commands require no running server.

```bash
python3 scripts/test_three_reload.py
python3 scripts/reload.py .runs/three-replay --three discoveries/plain-3x3 --replay evidence/three-reload.zip
```

The tests include a separate reconstruction of the passage and reset timings from the saved Java events. For a fresh live run, use the [pinned server and JDK](../THIRD_PARTY.md). The [restart harness](../scripts/reload.py) accepts a directory with `build.schem`, `interval-20.json` and `interval-28.json`. It writes `summary.json` and `reload.zip`.

```bash
cargo build --release --locked -j 1
python3 scripts/reload.py .runs/three-live --three discoveries/plain-3x3
```

These results cover two clean restarts in settled states at one position and orientation. They do not test crash recovery, in-flight piston saves, complete internal world metadata, manual player reachability or reloads of alternate carrier layouts. Six backing cells remain occupied while closed. The test establishes no category qualification or record.
