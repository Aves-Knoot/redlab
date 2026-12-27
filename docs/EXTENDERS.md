# Downward double piston extender

A single floor lever controls two downward sticky pistons. Their smooth stone payload moves down two blocks, remains there while powered and returns when the lever switches off. The first mechanism that worked in development used a 3×5×6 box. Folding its wire paths gave a **2×5×3 operating box with 15 occupied cells**. These measurements include the lever, payload, supports and the full two-block stroke. The initial occupied bounding box is 2×4×3. A temporary platform below the working box and temporary pillars are removed before the first test.

[Redstonegram’s listed downward double](https://redstonesquid.com/builds/10029) is observerless and has a listed volume of six. The catalogue does not specify enough about how it counts input, payload and travel space for a like-for-like comparison. Our mechanism uses one observer. This is an independently generated calibration build. There is no record or novelty claim.

## Reproduce

Run from the repository root using a fresh directory for each command.

```sh
cargo run --release --locked -j 1 -- extender-study .runs/down
cargo run --release --locked -j 1 -- validate .runs/down/best/layout.json .runs/down/best/interval-20.json .runs/down/check20 --matrix
cargo run --release --locked -j 1 -- validate .runs/down/best/layout.json .runs/down/best/interval-28.json .runs/down/check28 --matrix
```

The [Rust search](../src/extenders.rs) uses the project's pinned TickWright simulator targeting Java 26.3. The command saves all scores and first failures in `screen.json`, matrix rejections in `rejected.json` and run counters in `summary.json`. The `best` directory contains the placed layout, both protocols, materials, per-trial matrix results and three round-tripped schematic formats. Server capture and restart testing are separate from this command.

## Route and timing search

The generator starts with a two-piston stack. It generates a U-shaped upper wire route over a second path controlling the lower piston. Inserting a pulse stretcher lengthens both legs. Component directions follow signal travel, with repeater facings toward their inputs. The sensor end is placed before the observer, since placing the sensed lamp last can fire a pulse before warmup and drop the payload.

The generator varies the outbound feed between dust and one through four repeater ticks. The return path holds the upper motor an additional one through four repeater ticks. The pickup path can use an immediate observer output or a second repeater with one through four ticks of delay. A lower dust branch on its own stone support gives the lower motor a direct update when the input switches off. The study tests every timing with and without this branch.

The best route uses a dust feed, a two-tick repeater on the return leg and the immediate observer output. The lever starts the stroke before the return leg takes over. At release the lower piston pulls first, followed by the delayed upper piston. A lamp turning off then triggers an observer pulse. The lower piston reaches into empty space and pulls the payload the last block home. The [short vertical control](../fixtures/vertical/short.json) demonstrates the incomplete retraction problem.

| Generated family | Tested | Passed two cycles |
|---|---:|---:|
| Direct lamp and observer | 40 | 9 |
| Lamp and observer with pulse stretcher | 160 | 13 |
| Two stacked repeaters in place of the sensor | 200 | 0 |
| Stone supports with no pulse path | 40 | 0 |

The stacked repeaters failed placement at tick 120. The lower repeater could not support the upper one. They remain in the failure log as construction errors. The extra stone controls isolate the effect of omitting the pickup pulse in a buildable layout. Neither control family establishes any bound on observerless extenders. Every passing route used the lower dust branch. Search ranks by swept box volume, occupied count, sum of extension and retraction latency, individual latencies and route key. Only the first matrix survivor is exported.

## Checks

Player item actions place components, change repeater settings and remove temporary supports. Test the entire resting box at tick 120. At each of the last three ticks of each powered phase require the on-state lever, both extended bases, two fully formed sticky heads and the payload in the bottom cell. At the last three ticks of each unpowered phase require every cell to return to its initial state, including empty cells. Reject observed nonair writes outside the operating box. For the matrix, freeze the actual settled wire connections and repeat placement against that stricter target.

The first pass uses two cycles at 20 game ticks per input change. The finalist runs for 12 cycles at intervals of 20 and 28 game ticks, eight transforms and origins (0, 100, 0) and (15, 100, −1). All 32 simulator trials passed, with 42,624 of 42,624 checks matched. The last write in the moving column was game tick 6 on extension and 10 on retraction in all trials, counting the input tick as 1. This local timing measure covers the piston column only. The complete state checks continue through each endpoint. Finite tests leave other locations, neighboring blocks, save and reload behavior, and physical player reach open.

## Independent check on the official server

Both [20-tick](../evidence/down-double-20.zip) and [28-tick](../evidence/down-double-28.zip) tests passed on Java 26.3. In each set of 16 trials, Minecraft and Tickwright agreed on 394,728 ordered events. Across both sets, 384 cycles matched all 42,624 checks. The [offline replay](../scripts/down_evidence.py) reads every block change from the server capture. It found the single payload in its extended position continuously from tick 6 to release and the entire original block grid restored continuously from tick 10 to the next click. This confirms the end-of-tick observations for the tested intervals. The minimum safe input timing remains unknown.

[Build](../discoveries/down-double/best/build.schem) · [Litematic](../discoveries/down-double/best/build.litematic) · [Structure](../discoveries/down-double/best/build.nbt) · [Materials](../discoveries/down-double/best/materials.json) · [Search scores](../discoveries/down-double/screen.json)

The [generator summary](../discoveries/down-double/summary.json) covers simulation alone. The checks below consume the exported schematic separately.

```sh
d=discoveries/down-double/best
for h in 20 28; do
    ./redlab verify "$d/build.schem" "$d/interval-$h.json" ".runs/down-$h" --matrix
done
python3 scripts/down_evidence.py
```
