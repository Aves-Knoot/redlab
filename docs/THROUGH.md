# Opposed stacks with one remaining rear switch

The [fixed-piston follow-up](HANDOFF.md) eliminates the rear lever by changing the storage mechanism.

**Both double extenders and their storage pistons run in one layer.** This [simulation](../research/through/report.json) moves six stone panels. Reinstalling the other three panels and the three right-side pistons requires one rear switch on stone. That assembly opens and resets all nine panels in Tickwright. Both versions require externally timed lever uses. Neither has a single-input controller.

| Rig | Swept dimensions in world X, Y, Z | Occupied closed, including head | In-plane switches | Rear switches | Uses per cycle | Tickwright cycles |
|---|---|---:|---:|---:|---:|---:|
| [Earlier model](PASSIVE.md) | 6×9×2 | 47 | 0 | 11 | 64 | See previous trial |
| Six panels | 1×9×6 | 34 | 8 | 0 | 54 | 12/12 |
| Nine panels | 2×9×6 | 42 | 8 | 1 | 58 | 12/12 |

The six-panel test omits the right bank and its stones in rows 3–5. It tests a subsystem, with no finished right jamb. The nine-panel test includes all hardware, a complete stone frame when open and a 108-block box. The rear switch at (0,5,5) sits on stone at (0,4,5). Leaving it idle keeps three panels in the opening. The full door still lacks a way to activate that bank inside 54 blocks.

## Two ways to reuse a switch

Read the [mechanical diagram](ALTERNATIVE.md) with horizontal coordinates increasing southward, along world Z. The following pairs give (Z,Y). All eight in-plane switches use glass supports. The [fixture generator](../research/through/through.py) gives the exact order of simultaneous uses.

* The lower lever at (3,1) powers the parking piston above and the upward piston to the north. With both powered, the parking piston extends first and blocks the upward stroke. Later the shuttle moves the parking piston to (4,2). The same lever now operates the upward piston alone. Its power mask at (2,1) is 8 at both ticks 21 and 131 of the 10-tick trial. Changing the horizontal axis to eastward leaves the wrong stones at the first checkpoint.
* The upper lever at (1,8) powers the rear of the double extender and the downward piston under the switch. The front lever at (3,7) turns on during travel. At tick 44 the lowered front at (2,6) reads mask 1024, a quasi-connectivity signal from above and south. It stays extended after that signal goes away. At tick 71 releasing the shared switch also makes the lowered front retract. A second stroke at ticks 74 and 77 recovers that piston. The adjacent panel is already stowed, so its separate switch can be omitted. The closing sequence includes a final short pulse on the front to restore the center top panel.

## What was tested

A [timing sweep](../research/through/sweep.json) varied the front activation offset from zero to four ticks after the upper rear first turns on, the recovery offset from zero to five ticks after release, and the presence of the final pulse. It tested 60 schedules with one physical switch layout, one cycle each in the six-panel rig. Nine passed the three full-grid checks. Offsets 0–2 and 3–5 respectively passed together with the final pulse. Forty-two first missed opening and nine first missed reset. The two additional controls were the eastward layout and the idle rear switch.

The selected offsets were 1 and 3. Each rig ran three continuous cycles at each combination of two origins and two stage durations (10 and 12 game ticks). All 72 full-grid checks passed across the two rigs. Each cycle checks first storage, opening and complete reset at stages 4, 15 and 24. The shorter schedule therefore checks opening at tick 150 and reset at tick 240. The shared switch changes intermediate panel timing, so matching the old 24-stage trajectory is not required. The scorer checks initialization, uses, write bounds and all occupied cells at the three deadlines. The tests use raw initial states, one settling tick and ordinary lever interactions. They do not establish construction, survival reach, hallway visibility, persistence or universal vanilla equivalence.

The [server capture](../evidence/exchange-through.zip) confirmed all 12 six-panel and 12 nine-panel cycles in Java 26.3, including the 72 settled grids, collision checks at opening and exact resets. Tickwright matched all 147,552 ordered events and the piston power masks. The 60 timing variations remain simulator-only.

## Reproduce

Run from the repository root with the pinned toolchain. Use fresh output directories. The sweep checks for a STOP file between batches of ten. The tests regenerate the two reports.

```sh
cargo build --release --locked -j 1 --example control_trace
python3 -B research/through/through.py .runs/through
python3 -B research/through/sweep.py .runs/through-sweep
python3 -B -m unittest discover -s research/through
python3 -B research/passive/verify.py .runs/through-java --mode through --replay evidence/exchange-through.zip
cmp .runs/through-java/report.json research/through/report.json
```
