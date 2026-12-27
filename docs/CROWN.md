# One click closes the 3×3 door. Three panels stay put on release.

A [single-lever experiment](../research/passive/oneclose.py) now closes the nine stone panels in the right order for the floor mechanism to reset to its intended closed arrangement. It cannot reopen the passage. The two [smaller layouts](../research/passive/crown.py) run complete cycles with scripted clicks. All three are too large for the [record target](THREE_RECORDS.md).

## What the extra pulse changes

The single-lever mechanism occupies 12×10×4 with its wiring. The test box is 12×10×7 including the surrounding hallway. Coordinates start at the minimum corner of the test box. The aperture spans X = 2–4, Y = 3–5 at Z = 3.

The test starts open. A lever at (9,9,3) switches on at tick 1. The side observer at (6,6,3) produces two pulses starting at ticks 8 and 18. The new path through five observers ends at (7,5,3). Its pulse on ticks 12–13 fills the gap. A separate descending dust line carries the lever signal underneath the hallway. The last repeater turns on at tick 14, and the floor observer fires at tick 32.

At tick 48, the server was idle and both versions had nine stone panels in place. The floor told a different story.

| At Z = 3 | With the pulse | Without the pulse |
|---|---|---|
| X = 4, Y = 2 | Stone | Air |
| X = 5, Y = 2 | West-facing sticky piston | Stone |
| X = 5, Y = 3 | Air | West-facing sticky piston |

We compared the 7×9 layer to the working two-lever design, excluding only the four positions replaced for the new inputs. The version with the pulse matched at all 59 remaining positions. Removing the extra path and restoring a stone repeater support produced exactly the three differences above. A check confined to the nine panels would accept both versions.

On tick 49 the lever switches off. The extra path fires again at tick 70. At tick 134 three stones still occupy (3,3), (3,4) and (4,4) with the pulse. The control also leaves (2,4) occupied. The [recorded failures](../research/passive/oneclose.json) provide a test for the next experiment. Isolate the release edge, then compare its floor and side signals with the successful opening schedule below. Suppressing the extra pulse alone has no demonstrated solution.

## Two smaller layouts with timed controls

Both mechanisms use up-facing observers at the upper right. The eight-wide design uses the ceiling-mounted lever to trigger the side observer first. Its neighbor reads a dropper affected by both the lever support and the roof dust. The opening and closing responses differ. Two repeaters in the seven-wide design carry the roof signal from right to left. This removes the outer observer column of the [previous relay](RISER8.md).

The positions below omit Z, which is 3 for every lever. Ticks start at 1 for each transition. The harness closes first and waits 40 ticks before opening. It allows 72 ticks before the next close. Longer tests add 24 ticks to each window.

| Mechanism | Input | Closing clicks | Opening clicks |
|---|---|---|---|
| 8×9×1 | Lower (3,1) | 8 | 1, 20, 36 |
| 8×9×1 | Upper (7,7) | 1, 5, 11 | 2, 24, 46 |
| 7×9×1 | Lower (2,1) | 8 | 1, 20, 36 |
| 7×9×1 | Upper (6,7) | 1, 5, 11 | 2, 19, 24, 29, 46 |

The [timing screen](../research/passive/crown_search.py) tested 299 combinations for up to three cycles each. Of 153 ways to insert two upper clicks into the seven-wide opening schedule, six worked. The table uses the first. None of 25 pair removals or 111 variants using a four-tick gap in the middle of opening passed. Of eight timings for the middle lower click in the eight-wide design, only tick 20 worked. The two reference schedules also passed. These [results](../research/passive/crown_search.json) apply to the sampled schedules.

## Evidence in vanilla Java 26.3

| Test | Complete cycles | Cases | Ordered events |
|---|---:|---:|---:|
| [Eight-wide, ten clicks](../research/passive/crown.json) | 24 | 8 | 238,488 |
| [Seven-wide, twelve clicks](../research/passive/crown7.json) | 24 | 8 | 318,432 |
| [One lever, with and without the extra pulse](../research/passive/oneclose.json) | 0 | 4 | 50,134 |

Java and the simulator agreed on all 607,054 ordered events and all sampled piston power states. Both traces were scored independently. The two-lever trials covered two positions, two waits and two hallway materials, stone and quartz. Each case passed three complete cycles with exact grid restoration, clear open passages and blocked closed passages. The one-lever trials used stone at two positions for each version. Every trial retained the 72 wall blocks outside the mechanism plane. No sampled entities were present. The harness installs the initial block states and operates the levers on specified ticks. Ordinary construction, direct player and repeater compatibility, angled visibility and saved-world restarts remain unverified.

## Reproduction

Build the release examples, then run the following from the repository root. A STOP file beside the search report interrupts the search between batches. For a fresh server run, replace the replay option and its argument with `--archive` and a new archive path.

```sh
set -e
out=$(mktemp -d)
python3 -B research/passive/crown_search.py "$out/search.json"
cmp "$out/search.json" research/passive/crown_search.json
for mode in crown crown7 oneclose
do
    python3 -B research/passive/verify.py "$out/$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
    cmp "$out/$mode/report.json" "research/passive/$mode.json"
done
```
