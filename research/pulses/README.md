# Reducing a three-lever schedule to repeated pulses

The [three-control door](../folded/three/layout.json) can use the same eight-tick rear pulse for opening and closing. Each short front pulse can last two ticks. A single binary command can specify this schedule in software. **The physical door still uses three levers.** Its 9×11×1 box excludes the missing controller.

## Search

The [Rust timing sweep](../../examples/pulse_timing.rs) tests a fixed placement with variable timing. Each candidate starts in a fresh Tickwright world from the saved open state. Toggle levers in order and hold each phase for 48 game ticks. Require nine stones after closing, the exact initial grid after opening, and an empty block tick queue at the deadlines. Repeat twice. This stage omits construction and intermediate visibility. Six workers processed 32 batches.

The [summary](summary.json) records 65,464 jobs. Of those, 35,252 failed the initial close and 23,948 failed the first reset. The other 6,264 completed both cycles. All successes included the final front pulse. The sweep allows a zero-length tail to omit it. This result applies only to the tested template.

A candidate uses eight numbers measured in game ticks. Count the first use as time zero. Close by powering the rear for `width`, pulsing the front at `lead` for `short`, activating the wing at `wing` and holding the front from `hold`. Open by clearing the wing and front, waiting `delay`, then powering the rear for the same width and pulsing the front after the same lead. That pulse lasts `late`. From the start of the rear signal, wait `hold` before the final front pulse of duration `tail`.

Six successes have all short front pulses equal to two, the wing and delay equal to the rear width, and the hold equal to the width plus the lead. The shortest is [8, 2, 2, 8, 10, 8, 2, 2]. Its input edges are all on even ticks.

## A possible controller

Let X be the requested closed state and Dn a delay of n game ticks. The [schedule compiler](prepare.py) computes four ideal Boolean signals on a repeating input.

```
A     = X OR D8(X)
Rear  = A XOR D8(A)
Wing  = X AND D8(X)
Front = (Wing AND D2(Wing)) OR (D2(Rear) XOR D4(Rear))
```

| Command | Rear powered | Wing powered | Front powered |
|---|---|---|---|
| Close | 0–7 | 8 onward | 2–3 and 10 onward |
| Open | 8–15 | Off | 10–11 and 18–19 |

These are inclusive tick ranges. Rear release precedes wing activation on their shared tick. A physical implementation must reproduce the timing and update order under actual delays, signal strength and interference. The final XOR describes two pulses following the rear edges. Try an observer at that interface first. Count the controller, wiring and supports before any size comparison.

## Independent Java test

The [28-tick](../../evidence/pulse-28.zip) and [40-tick](../../evidence/pulse-40.zip) command intervals each passed 128 cycles using the stock Java 26.3 server. Each interval ran eight cycles at two origins across all eight transforms. This test constructs the rig with item placements and removes temporary scaffolding before the first command. The two implementations agreed on all ordered events. The compiled schedule checks the nine closed stones and full open reset on the last two ticks of their respective phases. It allows intermediate bounce. No world reload or player-operated controller was tested.

## Reproduce

From the repository root use fresh directories. A file named `STOP` in the timing output directory stops the sweep at the next batch boundary. Each numbered batch stores its histogram of completed phases and all successful tuples.

```sh
cargo run --release --locked --example pulse_timing -- .runs/timing
cmp .runs/timing/summary.json research/pulses/summary.json
python3 research/pulses/prepare.py .runs/commands
python3 -B -m unittest discover -s research/pulses
for hold in 28 40
do
  ./redlab verify research/folded/three/layout.json ".runs/commands/pulse-$hold.json" ".runs/replay-$hold" --matrix
done
```
