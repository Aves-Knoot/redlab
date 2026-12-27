# A passive rear drive for the upper stack

**Five switches, 40 clicks and 43 occupied cells when closed.** The 6×9×1 [handoff](HANDOFF.md) can dispense with the upper rear switch R. The two remaining upper switches F and H now operate seven pistons. This test keeps L, Z and K on the lower half unchanged. All five switches still require a timed sequence. The experiment provides no single-input or record result.

## Route across the top

Keep the lever H at (5,6) and change its ceiling support to a downward-looking observer. Put stone above it at (5,8). Two repeaters with their inputs facing east run west from there at (4,8) and (3,8), each on glass and set to one redstone tick. Replace R at (2,8) with stone to receive the signal. The [generator](../research/upper/upper.py) includes the precise states and switch order. The observer and repeaters run freely. Only levers appear in the input list.

The three upper rows are shown closed. Letters d, e and w denote sticky pistons facing down, east and west. G is glass, # is stone, O is the observer and each < is a repeater.

```text
8  Gd#<<#
7  FddGGO
6  e...wH
   012345
```

At the eight-game-tick setting H changes at ticks 18, 23, 33 and 36 during opening and at 151 and 152 during closing. The observer turns on at 19, 24, 34 and 152. The last two pairs of lever changes each generate a single pulse. The eastern repeater turns on two game ticks after each observer rise. The western one follows two ticks later. The delayed pulses let the right-side storage piston complete its handoff before the upper single piston and rear base actuate.

## Timing search

Upper opening uses `F+ F-1 F+H+5 H-F-6 F+3 F-1 H+3 H- F!`. Upper closing uses `F! H+1 H-2 F+1 F-`. Signs turn levers on and off. An exclamation point is a one-game-tick pulse. A final digit gives the stage duration in game ticks. Other stages take the chosen ordinary delay. During closing, shortening the two holds after the H pulse removes a final F pulse from the initial eight-click upper close.

The bounded [replay results](../research/upper/report.json) use full cycles in the pinned Tickwright engine. Each simulation runs up to three cycles and stops at the first missed checkpoint or escape. Groups below overlap, so their passing counts do not represent unique solutions.

| Changes from the hand-selected sequence | Tested | All three cycles matched | First failure |
|---|---:|---:|---|
| Four opening intervals with the initial upper close | 54 | 12 | 36 opening, 6 outside the box |
| Three closing intervals with the last F pulse removed | 30 | 6 | 24 reset |
| Ordered repeater settings from 1 through 4 | 16 | 1 | 15 opening |
| Replace observer with glass | 1 | 0 | 1 opening |

Only the 1/1 repeater pair passed with the chosen inputs. The tests cover the specified layouts and timings. They give no lower bound on the number of inputs.

## Full traces

The separate control_trace runner replayed two origins and stage durations of 8, 10 and 12 ticks. It recorded 125,514 ordered events. All 18 continuous cycles across six fixtures passed the complete open and closed grid checks. The eight-tick trial checks opening at tick 107 and reset at 162. The verifier also checks setup, write bounds, actual lever uses, frame and passage cells. Both runners use Tickwright. The results here do not cover vanilla behavior, construction, survival reach, reload, hallway or other orientations.

Use a fresh output directory. The generator checks for STOP between batches of ten. It retains the fixtures and simulator traces locally.

```sh
cargo build --release --locked -j 1 --example control_trace --example planar_drive
python3 -B research/upper/upper.py .runs/upper
cmp .runs/upper/report.json research/upper/report.json
python3 -B -m unittest discover -s research/upper
```
