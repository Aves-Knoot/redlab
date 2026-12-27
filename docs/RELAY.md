# One lever and a six-block stone passage

The [timing experiment](../research/pulses/README.md) required three independently scheduled levers. A physical circuit now generates the sequence from a single lever. The assembled door passed **128 cycles** in vanilla Java 26.3 and a separate **eight cycles across two restarts**. It occupies 9×11×6, or 594 bounding cells. This is a controller experiment, well above the [size targets](THREE_RECORDS.md).

[Layout](../discoveries/relay-3x3/layout.json) · [Materials](../discoveries/relay-3x3/materials.json) · [Sponge](../discoveries/relay-3x3/build.schem) · [Litematica](../discoveries/relay-3x3/build.litematic) · [Structure](../discoveries/relay-3x3/build.nbt) · [Audit](../discoveries/relay-3x3/audit.json)

## How the controller works

The lever at (0,10,5) starts a short path and a delayed path to a lamp. An observer at (2,10,2) reads the lamp. A repeater and two staggered taps stretch the rear pulse to ten game ticks. An eight-tick pulse was too short in the physical circuit. The other branch drives the side banks and holds the front actuator on during closure.

The rear dust also powers a note block at (5,9,0). An observer at (6,9,0) detects both edges. A one-delay repeater at (5,8,0) carries its output to the front actuator. The earlier direct observer fired too soon. The new front pulses start four game ticks after the corresponding note block change when the hold line is inactive.

| First cycle in the 60-tick capture at origin zero | Closing | Opening |
|---|---|---|
| Rear note block powered | 14–23 | 32–41 |
| Side repeaters switch | On at 22 | Off at 22 |
| Front repeater powered | 18–19, then held from 24 | Through 23, then 36–37 and 46–47 |
| All nine aperture cells reach their final state | 29 | 48 |
| Complete opening frame and reset | — | 50 |

Ticks start at one on each lever action. The table describes observed signals including the hold line. Earlier designs with [exposed adhesive backing](FOLDED.md) are smaller. This build uses stone throughout the open passage's twelve non-corner frame positions at all six depths, and leaves all 45 approach cells behind the closed panel vacant.

## Search and controls

We adapted the local three-input mechanism by hand, then [enumerated](../src/relay.rs) all four settings for each of four repeaters. The order is (4,10,5), (5,10,1), (7,8,1), (3,10,2). Each trial built the door and checked two cycles at one rotation and location. Four settings out of 256 passed. The [full results](../discoveries/relay-3x3/screen.json) include first failures. We retained the original successful settings (2,2,1,4) for the server test. The other three hits have simulation evidence only. A regression removes the note block observer and requires rejection.

| Stage | Box | Initially occupied | Java cycles | Evidence |
|---|---|---:|---:|---|
| [First controller](../research/relay/wide.json) | 9×11×10 | 152 | 192 | [Per-case scores and digests](../research/relay/wide-runs.json) |
| [Folded controller](../research/relay/base.json) | 9×11×6 | 133 | 192 | [Per-case scores and digests](../research/relay/base-runs.json) |
| Enclosed passage, 55 added stones | 9×11×6 | 188 | 128 | [60 ticks](../evidence/relay-hall-60.zip) and [72 ticks](../evidence/relay-hall-72.zip) |

The two preliminary tests checked closure and exact reset. Only the final row includes the complete passage protocol and paired trace archives. Each row uses two intervals, four rotations with and without reflection, and two positions.

## Independent checks

The [audit](../scripts/relay_audit.py) validates the archived hashes, construction plan counts, schematic, expected protocol, click schedule, dimensions and chronological events. It replays block writes for every game tick and compares the complete ordered event arrays. All 3,106,608 events and 140,672 behavioral checks agreed per backend. The fixture starts with a 54-cell stone foundation. Placement requires 301 actions including 113 temporary stones, 17 repeater adjustments and 167 removals. Every operating write stayed in the counted box. We measured 188 cells occupied when open, 196 when closed and 197 distinct occupied positions during operation. The 45 rear approach cells stayed clear and the 60 inner frame positions stayed stone at every operating tick boundary. The front rim is scored in the open state.

A [separate restart test](../evidence/relay-reload.zip) built the door across a chunk boundary at (15,100,−1). After three lever actions a clean shutdown saved the closed door. A second process restored all 196 cells and clicked the lever five more times. The third restored all 188 open cells and completed four cycles at a longer interval. All 185,999 door events agreed with the uninterrupted simulation. The test excludes crash recovery, moving saves and manual placement reach. The enclosure test does not certify angled visibility, entry from every side, repeater input compatibility or community eligibility.

## Reproduce

Run with the project toolchain and fresh output directories. The sweep exports all three schematic formats and checks their round trips. Creating a STOP file in the sweep directory stops between batches of four.

```sh
cargo build --release --locked -j 2
./redlab relay-study .runs/relay
cmp .runs/relay/build.schem discoveries/relay-3x3/build.schem
python3 -B scripts/relay_audit.py evidence/relay-hall-*.zip
python3 -B scripts/reload.py .runs/relay-check --relay discoveries/relay-3x3 --replay evidence/relay-reload.zip
```

For fresh Java captures, use the [local server setup](../THIRD_PARTY.md). The last two commands reproduce the preliminary folded case. Substitute wide for base to test the first layout.

```sh
python3 -B scripts/verify_many.py .runs/relay-live .runs/relay --jobs 1
python3 -B scripts/reload.py .runs/relay-restart --relay .runs/relay
python3 -B research/relay/prototypes.py base .runs/base
python3 -B scripts/verify_many.py .runs/base-live .runs/base --jobs 1
```
