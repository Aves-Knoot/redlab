# Two physical levers and one vibration sensor

**The 6×9×1 rig opened and reset in 12 Java 26.3 cycles using two levers. An unrelated switch can also pull out the top-left panel.** That failure and the 36 scripted clicks per cycle each rule this design out under the [door rules](THREE_RECORDS.md). The result is a way to study how a vibrating piston assembly can generate its own sequence of pulses.

[Fixtures](../research/passive/listen.py) · [Search](../research/passive/listen_search.py) · [Search results](../research/passive/listen_search.json) · [Operating traces](../evidence/exchange-listen.zip) · [Interference traces](../evidence/exchange-stray.zip)

## Hardware and timing

Start with [the three-lever assembly](COUPLED.md). Replace F at (0,7,0) with a calibrated sculk sensor facing north. Its calibration input is unpowered. H at (5,6,0) starts off and K at (4,0,0) starts on. All other blocks stay in place. The two levers receive independent inputs. No lever clicks simultaneously with another. Tick one starts each transition.

| Event | Opening | Closing |
|---|---|---|
| H toggle | 4 41 45 49 62 67 76 77 98 101 113 126 | 18 24 26 29 41 43 47 49 |
| K toggle | 6 9 11 15 19 23 27 28 30 33 | 1 3 8 9 12 14 |
| Sensor activation observed in Java | 8 34 57 82 104 130 | 8 33 55 |

Only the first two rows are scripted. The sensor responds to vibrations and drives the upper left assembly. The [earlier synchronized timing](TANDEM.md) ran faster. It still needed a third physical lever even though two levers received identical timings.

## Search and continuous replay

The [clocked search](../examples/planar_drive/route/clocked.rs) fixes K at the previous lower timing with a five-tick offset for opening. It tries toggling H or waiting each tick. It tracks the sensor's hidden state, including vibrations in flight, when deciding whether two states look alike. A nonzero beam seed enables ranking by grid differences, path length and deterministic noise, within 36 free clicks and 190 ticks. The score weights a misplaced stone at (1,4) particularly heavily. The hash and the sensor debug representation are implementation details of the pinned tools. Pruning can discard valid paths.

| Transition | Seed | Width | Steps simulated | Width drops | Escapes | First match |
|---|---:|---:|---:|---:|---:|---:|
| Open | 2 | 480 | 125,818 | 41,687 | 593 | 145 |
| Close | 1 | 205 | 23,923 | 8,175 | 107 | 75 |

The search script reproduces these two successful settings. It uses a horizon of 145 ticks. It joins the two paths, replays three continuous cycles and tries removing two toggles from one lever in one transition. Each round keeps a passing program, preferring fewer overlapping inputs and earlier final H actions. The count fell from 46 to 36 clicks. All 154 remaining pair deletions failed. Other programs may be shorter.

The [Java score](../research/passive/listen.json) covers origins (0,100,0) and (15,100,−1) with final intervals of 40 and 80 ticks, counting the last click tick. Each combination ran three cycles. The first opening and reset checks were at ticks 165 and 253 for the shorter interval, 205 and 333 for the longer one. These are deadlines. All four traces matched simulation on 198,936 ordered events in total and on the power masks. The server checked the clear passage, idle checkpoints and lack of auxiliary entities. Replay compared the complete grid including the twelve rim stones at each opening, the initial grid at reset and the location of each write.

## Why the sensor fails

The [interference test](../research/passive/stray.json) leaves H and K alone. It clicks a separate lever at (0,7,3) on ticks 1 and 121, attached to stone at (0,7,4). Both origins gave the same results. The test apparatus occupies five layers.

| Material at (0,7,1) | Sensor activations | Writes in the door layer | At ticks 120 and 240 |
|---|---|---:|---|
| Air | 3 and 123 | 26 | Panel (1,5) missing |
| Stone | 3 and 123 | 26 | Panel (1,5) missing |
| White wool | None | 0 | Closed grid unchanged |

Wool outside the operating layer blocked this particular source. It adds depth and does not establish protection from other directions. No player movement, regular hallway, independent construction, reload or repeater tests are claimed for this rig.

## Reproduce

Use a fresh directory for each invocation. The search checks for a STOP file between batches. Omit the replay argument to run the corresponding live capture with the configured Java server.

```sh
cargo build --release --locked -j 1 --example planar_drive --example control_trace
python3 -B research/passive/listen_search.py .runs/listen-search
cmp .runs/listen-search/report.json research/passive/listen_search.json
for mode in listen stray; do
  python3 -B research/passive/verify.py ".runs/$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
  cmp ".runs/$mode/report.json" "research/passive/$mode.json"
done
python3 -B -m unittest discover -s research/passive
```
