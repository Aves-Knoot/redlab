# Rotations, mirrors and fixed holds for the imported 3×3 controls

Both [Redstonepedia controls](CONTROLS.md) kept their original stable timings through **192 additional cycles** on the official Java 26.3 server. Tickwright matched all 1,100,208 ordered events and 203,840 piston drive readings. The 56-volume control bounced in every opening. The 63-volume control stayed clear once it opened.

| Control | Java cases | Stable open / closed in game ticks | Bounces | Events | Writes | Piston drive readings |
|---|---:|---:|---:|---:|---:|---:|
| [rp56](../records/redstonepedia/56/source.txt) | 32/32 | 36 / 19 | 96/96 | 478,368 | 31,104 | 101,248 |
| [rp63](../records/redstonepedia/63/source.txt) | 32/32 | 15 / 15 | 0/96 | 621,840 | 28,032 | 102,592 |

The [original attribution](../records/redstonepedia/manifest.json) and [license](../records/redstonepedia/LICENSE) apply. Both are imported controls. The separate [source-position run](CONTROLS.md) uses 32 offsets in one orientation and clicks at idle. This follow-up tests the following combinations for each design.

* Rotate clockwise through 0°, 90°, 180° and 270°. Repeat after reflecting local X. The transformation includes dust connections, block-facing properties, input positions and the full passage. The results use the original width, height and depth order when scoring the rotated volume.
* Place the minimum corner of the transformed box at (0, 100, 0) and (15, 100, −1). At the second origin, the wide axis crosses the X=16 or Z=0 chunk boundary.
* Click the powered lever at tick 1 and keep a fixed **42 or 59 game ticks** between toggles. The intervals exceed the slowest previously observed idle time of 38 ticks. Each run covers three open-close cycles, including the final full hold. All six edges must be idle at their deadlines.

## What changed with orientation

The 63-volume mechanism produced 19,461 events in each of `r180`, `r270`, `mr0` and `mr90`. The other transforms produced 19,404 each. Comparing `r180` and `r0` at the first origin with 42-tick holds shows 54 additional queued block events and three additional executions over three cycles. This difference between orientations left the door timing intact. Both backends agreed within each run.

In every 56-volume cycle the opening cleared at tick 28, blocked at 31 and stayed clear from 36. All closed states returned to the complete initial grid of block states. All 59,136 observed non-air or air writes were inspected, with every non-air result inside the declared box including the lever. Native collision checks and the independent exact-air test agreed throughout the 3×3×7 passage. Each lever toggle notified its support and the position behind the support. No entities were observed in the watched area at rest or at any of the 19,392 end-of-tick samples.

**Limits.** As in the first controls, raw initialization restores three extended pistons. The test still needs legitimate player construction and reload evidence for section 14. The open frame is 12/12 matching material, the closed frame 3/12. These observations do not certify full seamlessness or a record. Sampling at tick boundaries cannot rule out entities that existed only within a tick. The positions and intervals bound the result.

## Offline replay and fresh capture

Run at the repository root with the [project toolchain](../THIRD_PARTY.md). Use fresh output directories. The [archive](../evidence/spatial.zip) contains 64 fixtures and a filtered GameTest log. Forty distinct Java trace bodies reproduce the 64 original files exactly after restoring names and origins. Offline replay checks their SHA-256 hashes, then replays the fixed click schedules in Rust and compares the full results. The three regression tests check state transformation, custom geometry and a lost support notification on a mirrored quarter-turn.

```bash
python3 scripts/spatial_tests.py
python3 scripts/spatial.py .runs/spatial-replay --replay evidence/spatial.zip
```

For a fresh Java 26.3 capture, set Java 25 on PATH and make the locked dependencies available. The [script](../scripts/spatial.py) reuses the existing Java driver through [controls.py](../scripts/controls.py). It changes only the test fixture, timing and observations. The JVM uses two processors and a 1,400 MiB heap limit.

```bash
cargo fetch --locked
python3 scripts/spatial.py .runs/spatial-live --archive .runs/spatial-live.zip
```

Both commands accept `--engine target/release/examples/control_trace` for a previously built release example. The report keeps the first order or power discrepancy and out-of-box event when applicable. Missing or mismatching cases prevent a pass.

## Trying compact derivatives

Pass `--candidate path.json` for one derivative instead of the reference pair. Use local zero-based coordinates for a closed layout in the X-Y plane. Include exactly these fields.

| JSON field | Meaning |
|---|---|
| `size` | [width, height, depth] of the counted box including one lever |
| `blocks` | Unique non-air [x, y, z, canonical Java block-state string] rows, including supports |
| `lever` | [x, y, z] of the powered lever |
| `door` | Minimum corner of the nine identical panels. May instead be given by `--door X Y Z` |

Panels must be stone, smooth stone or vertically oriented oak logs. The accepted palette is explicit in `spatial.py`. The derivative must stay inside its initially occupied swept dimensions, including every support, excluding only the lever position from the source volume calculation. Reference speed is not imposed on a derivative. The same 32-case matrix and the other functional checks still apply. Reuse the identical candidate file when replaying the derivative archive.

For example, these commands prepare a candidate file from a restored source fixture and exercise the same input schema used for future edits. Preserve the [source credit](../records/redstonepedia/manifest.json) for all derivatives.

```bash
python3 - <<'PY'
import json
from pathlib import Path
f = json.loads(Path(".runs/spatial-replay/fixtures/rp63_p0_h42@r0.json").read_text())
candidate = {key: f[key] for key in ("size", "blocks", "lever")}
candidate["door"] = [2, 3, 0]
Path(".runs/spatial-candidate.json").write_text(json.dumps(candidate))
PY
python3 scripts/spatial.py .runs/derivative --candidate .runs/spatial-candidate.json --archive .runs/derivative.zip
```
