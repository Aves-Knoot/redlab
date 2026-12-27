# When two working door halves jam

A single center block changes the outcome. Both isolated slime arms succeeded in Java 26.3. Every assembly with two slime arms closed correctly and failed to clear the aperture. Changing the right center slime block at local (4, 2, 0) to honey made all 32 trials pass. The lever, wiring, floor, occupied count and swept volume of the assembled designs stayed fixed.

This tests the [paired search pilot](PAIRED_COMPARISON.md) from revision `2f1b580b61cfd0e81e1a7b8f9b89cab986eca99e`. The four layouts and eight input protocols are [frozen here](../research/paired/). The simulation and the official server handle construction and operation independently. The [offline checker](../records/composition.py) scores the archived observations again and compares them with [the pilot's complete matrix](../research/paired/matrix.json).

## Java observations

| Fixture | Initial occupied | Passed at 8 gt | Passed at 12 gt | Correct closures | Exact open resets | Protocol checks per trial |
|---|---:|---:|---:|---:|---:|---:|
| [Left arm](../research/paired/left.json) | 25 | 16/16 | 16/16 | 384/384 | 384/384 | 807/807 |
| [Right arm](../research/paired/right.json) | 25 | 16/16 | 16/16 | 384/384 | 384/384 | 807/807 |
| [Both slime](../research/paired/joined.json) | 28 | 0/16 | 0/16 | 384/384 | 0/384 | 930/1,146 |
| [Right honey](../research/paired/repair.json) | 28 | 16/16 | 16/16 | 384/384 | 384/384 | 1,146/1,146 |

The [per-run audit](../records/composition.json) covers 128 simulator and server trace pairs. They agreed on 4,137,648 ordered events. Both scorers matched 118,080 of 124,992 protocol expectations. All 6,912 missed expectations came from the jammed pair. They are repeated observations across cycles and related placements.

The isolated trials check one three-block column while the other column stays empty. The paired trials require all six cells. Arriving at the correct closed materials took three game ticks, counting the input tick as one. Successful openings reached uninterrupted aperture air on the input tick. The pistons and payload may still be moving outside the aperture. Exact reset compares every observed block state with the settled construction at the **end** of each open interval.

### First jam at the unrotated origin

At the eight-tick interval, the lever closes the door on tick 45. Smooth stone and slime fill the six target cells by tick 47. On tick 53 the right piston begins retracting first. The two adjacent slime blocks move together. Both columns slide toward the right. At tick 55 the two piston bases have retracted but the payload now occupies columns 3 and 4. Column 3 still blocks half the opening. The first failing protocol check at tick 59 finds air where the bottom smooth stone should have returned at (1, 1, 0). The same check fails at tick 67 for the longer interval. Across all 384 joined openings, three aperture cells remain occupied at the endpoint.

## What the test covers

The captures ran from worktree revision `b70480252d15912cae0421a56bfbab129a81ac03` with the shared Redlab release executable (SHA-256 `2c0289ee2f25bc6ca41953ea5fc42099e3ecd682ddbe34f4ae93a53fb3eba783`), TickWright `5ad71da4b5449da3605185c91049beb7459fe28a`, Java 25.0.5.1, and the [pinned official 26.3 server and observation harness](../scripts/vanilla.py).

Each trial starts on six supplied stone floor blocks. Ordinary item placements build the remainder. After 44 game ticks of construction and settling, 24 uses of one lever drive 12 close/open cycles at the selected interval. Four rotations and their reflections run at (0, 100, 0) and (15, 100, −1), including chunk-boundary placements. The swept dimensions stay within 6 × 6 × 1 after accounting for rotation, including the base, lever and supports. Every non-air write contributes to the bounds.

The [archive](../evidence/paired-composition.zip) retains the failed assemblies alongside the passing cases. Each scenario has a build, resolved fixtures, protocol, two scores per trial and filtered server summaries. Each simulator and Java trace has its own original-byte SHA-256. The zip stores 64 distinct event arrays across 256 traces, with precise prefixes and suffixes in `traces.json`. The checker reconstructs each byte stream, checks the hashes and identities, compares the complete ordered events, then replays writes against the protocol and an independent payload and reset test. A missing capture or a mismatch makes the audit stop.

The test covers these placements and timings only. It does not exercise reloads of these four fixtures, player reach, survival resource acquisition, or alternative update schedules. The paired repair belongs to the same family as the [generated 2×3 door](../discoveries/paired-2x3/). The repair's lever is at (2, 5, 0), while the earlier build uses (1, 5, 0). Treat this as a calibration case. No separate discovery or record is claimed.

## Replay

From the project root, use Python 3.12 or later. The first command checks all 128 cases without launching Minecraft. The second prints one original server trace.

```sh
python3 -B records/composition.py
python3 -B records/composition.py --trace vanilla/paired_joined_8_0@r0.json
```

For a fresh capture, use the project's [setup instructions](../README.md) and a new directory. The joined trials intentionally return a failing exit code. The checker requires complete Java evidence of those failures and rejects missing data.

```sh
set -eu
mkdir -p .runs
out="$(mktemp -d "$PWD/.runs/composition.XXXXXXXX")"
for side in left right joined repair; do
  for interval in 8 12; do
    run="$side-$interval"
    ./redlab verify "research/paired/$side.json" "research/paired/$run.json" "$out/$run" --matrix ||
      test "$side" = joined
  done
done
python3 -B records/composition.py --pack "$out" --archive "$out/replay.zip"
```
