# Driving the floor and ceiling from the same lever

The [four-lever door](CROSSFEED.md) now works with **two levers**. A sensor handles one floor input. A physical delay line carries the other floor input to the ceiling. The right lever can start both transitions with the same three pulses. The complete 3×3 opening cleared and reset on each of 96 vanilla Java 26.3 cycles across the experiments below.

**The two-lever test still takes 15 scripted clicks to open and seven to close.** The [community rules](THREE_RECORDS.md) require one device, one use to open and another use to close. Even before adding a controller, the single-layer two-lever test occupies 90 cells. The smaller three-lever test needs 24 clicks. Neither qualifies for a record.

## Java evidence

| Experiment | Test box | Occupied closed / open | Clicks per cycle | Cycles | Ordered events | Files |
|---|---|---:|---:|---:|---:|---|
| Floor sensor | 7×8×1 | 43 / 39 | 24 | 24 | 211,200 | [Java](../evidence/exchange-valve.zip) · [Score](../research/passive/valve.json) |
| Rear delay line | 7×9×3 | 64 / 60 | 22 | 24 | 295,668 | [Java](../evidence/exchange-riser.zip) · [Score](../research/passive/riser.json) |
| Single layer | 9×10×1 | 66 / 62 | 22 | 24 | 394,548 | [Java](../evidence/exchange-outline.zip) · [Score](../research/passive/outline.json) |
| Same layer with shared pulses | 9×10×1 | 66 / 62 | 22 | 24 | 390,264 | [Java](../evidence/exchange-burst.zip) · [Score](../research/passive/burst.json) |

Each row combines two origins, two schedules, two waiting intervals and three consecutive cycles per fixture. Origins were (0,100,0) and (15,100,−1). Open and closed checkpoints were 216 and 80 game ticks after the start of the corresponding transition for the sensor test and 224 and 96 for the other tests. The longer variant adds 32 ticks to each interval. These are deadlines. Measuring earliest completion requires separate tests.

The [verifier](../research/passive/verify.py) compared every ordered event and piston power sample against Tickwright and graded both traces separately. It checked the initial grid, lever uses, in-box writes, cleared opening, twelve stone frame cells, nine closed panels and exact grid reset. The Java probe checked idle deadlines, collision across the seven-block-deep passage at each open checkpoint, support and entity samples. The tests start from specified block states in one orientation. Construction, quartz substitution, a built hallway, angled visibility, external vibration resistance, player and repeater input, rotations and persistence remain unverified for these layouts.

## How two controls disappeared

1. Replace the obsidian on the left with an ordinary sculk sensor, remove its lever and start the sticky piston above the sensor retracted. In the [three-lever test](../research/passive/valve.py), the first opening activates this sensor at ticks 6, 53, 116 and 159. It activates again seven ticks into closure. Stone and a calibrated sensor both failed with the same timing. None of 70 attempts to remove a pair of clicks on a single lever worked. Of 85 final right-side pulses, 29 passed. A three-tick pulse worked for starts 189 through 194. Java checked both ends of that interval. [Search](../research/passive/valve_search.py) · [Results](../research/passive/valve_search.json)
2. Replace the ceiling lever with a signal from floor lever A. The [rear route](../research/passive/riser.py) uses five repeaters and four torches. The [single-layer route](../research/passive/outline.py) uses six repeaters and four torches. Both set the repeaters to eleven redstone ticks in total. Every recorded change at the final repeater came 29 game ticks after the corresponding use of A. The verifier checks all 18 changes per fixture, including polarity.
3. Running the return wire above the dropper triggered it early through quasi-connectivity. In the simulated negative control the opening worked, then a stone stopped at (3,4) instead of (4,4). A note block at (2,8) restored the pulse from the adjacent observer. Of 216 repeater settings with equal total delay, 126 passed three cycles and 90 produced motion outside the box. Individual delays matter when pulses are close together.

## One-layer layout

View along Z. The passage occupies x = 4…6 and y = 4…6. The top repeaters face along the signal path toward the right, the bottom ones toward the left. Digits show repeater delay in redstone ticks. The initial state has A on and F off.

```text
      closed        open
     012345678    012345678
  9 |#311~~~  |  |#311~~~  |
  8 |TGNODDDS |  |tGNOdddS |
  7 |# O#***dG|  |# O####dG|
  6 |t ##### F|  |T ##   #F|
  5 |# e ### w|  |# e#   #w|
  4 |T e ### w|  |t e#   #w|
  3 |# S>#*#w<|  |# S>###w<|
  2 |t  GAUOuC|  |T  GAuOuC|
  1 |#321~    |  |#321~    |
  0 | GGGG    |  | GGGG    |
```

A and F are levers. Lowercase e, w, u and d are sticky pistons pointing east, west, up and down. Capitals mark extended bases and * marks a head. The angle brackets mark ordinary pistons. O is an observer, N a note block, S an ordinary sensor and C a calibrated one. T and t are lit and unlit torches, ~ is dust, # is stone and G is glass.

## Timing that both transitions can share

Each number is a game tick relative to the start of the transition. Each click toggles the indicated lever. The last opening pulse can shift from 175–177 to 177–179.

| Lever | Opening | Closing |
|---|---|---|
| F | **1, 3, 5, 7, 11, 13**, 81, 103, 175, 177 | **1, 3, 5, 7, 11, 13** |
| A | 9, 77, 129, 139, 145 | 6 |

The first three pulses on F now coincide in both directions. The first click on A comes three game ticks earlier on closing. The other opening clicks still need an internal source. The earlier two-lever tests used a different sequence ending with a pulse at tick 176 lasting one or three game ticks.

The [timing search](../research/passive/outline_search.py) found no match among 586 equally spaced, equal-width closing programs. Allowing two, four or six game ticks between toggles on F with A on an even tick gave five closing matches and zero opening matches in 1,701 trials each. Moving the first A click to an odd tick gave six opening matches. The two selected full programs also aligned the remaining opening clicks on odd ticks. Requiring the same first A click and same first six F clicks for both directions failed in 4,471 trials with a fixed opening tail. A separate bounded search limited F to four closing clicks and varied A across ticks 1–16. All sixteen beams missed. They discard states, so these failures establish no lower bound. [Results](../research/passive/outline_search.json)

The next experiment is to generate the three shared pulses from one edge and test what breaks when the lever uses are replaced with actual wiring. The sensors can hear the input itself. A matching power waveform alone may change their response.

## Reproduce

Build the release examples first and choose unused output directories. The searches check for a STOP file between batches. For new [Minecraft captures](CONTROLS.md) replace each replay flag with the archive option and a fresh zip path.

```sh
set -e
for m in valve outline
do
    python3 -B "research/passive/${m}_search.py" ".runs/$m-screen"
    cmp ".runs/$m-screen/report.json" "research/passive/${m}_search.json"
done
for m in valve riser outline burst
do
    python3 -B research/passive/verify.py ".runs/replay-$m" --mode "$m" --replay "evidence/exchange-$m.zip"
    cmp ".runs/replay-$m/report.json" "research/passive/$m.json"
done
```
