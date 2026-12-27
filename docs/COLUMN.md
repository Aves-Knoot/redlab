# One three-high stone column

One floor lever lowers two stone blocks and lifts a third into the same plane. In the tested Tickwright runs the face stayed closed from game tick **6**. After release the passage stayed clear from tick **8** and the entire resting block grid matched from tick **10**, counting the click as tick 1.

The module occupies 34 cells in a 3×9×4 operating box of volume 108. Two slime blocks travel behind the upper stones and remain visible from the reverse side. This is an intermediate mechanism for composing a door. The test closes one column only. It leaves the next column free, uses the third lane for wiring and establishes no record or seamlessness claim.

[Layout and layers](../research/column/best/layout.json) · [Sponge](../research/column/best/build.schem) · [Litematica](../research/column/best/build.litematic) · [Structure](../research/column/best/build.nbt) · [Materials](../research/column/best/materials.json)

## Mechanical arrangement

The [generated downward double](EXTENDERS.md) supplies the two-block stroke. The [generator](../research/column/search.py) lifts that mechanism four cells and replaces its load with a two-high slime carrier. It adds an upward sticky piston below the face and a descending dust path outside the passage. No imported 3×3 layout participates in this search.

The table uses zero-based coordinates in the layout. Both moving stacks are at x = 0. Look toward decreasing z to see the stone face.

| Part | z | Open y | Closed y |
|---|---:|---|---|
| Downward sticky bases | 2 | 7, 8 | 6, 8 |
| Slime carrier | 2 | 5, 6 | 3, 4 |
| Upper stones | 3 | 5, 6 | 3, 4 |
| Lower stone | 3 | 1 | 2 |
| Upward sticky base | 3 | 0 | 0 |

The lever at (1, 8, 2) drives the top mechanism. A dust branch starts beside the carrier, steps down the far side at x = 2 and returns to (1, 1, 3) over the block next to the upward base. Obsidian at (1, 5, 2) keeps the dust support fixed beside the slime. The lower piston carries a single stone. The top motor lowers the carrier in two steps. On release the motor pulls once, retracts the lower base, then briefly reactivates that base via the lamp and observer to retrieve both stones.

## Bounded timing search

The [score log](../research/column/screen.jsonl) contains the complete Cartesian product of four choices. In order, each gene encodes the top return repeater delay (1–4), top feed (0–4), descending branch feed (0–4) and support material (obsidian or stone). Zero selects dust. Positive numbers are repeater settings. The search fixes all other geometry and uses one input.

[Tickwright's batch adapter](../examples/control_trace.rs) places raw states, updates dust connections, delivers neighbor notifications and settles for 12 game ticks. The screen checks the initial non-wire states and requires unpowered dust at every intended wire. Two cycles use 20 game ticks per lever state. The last three ticks of each closed phase require three stones, two carrier blocks, the powered lever and air in the other 19 cells of the passage. That passage spans x = 0–1, y = 2–4 and all four depths. Opening must restore every block state. A nonair write outside the box during operation fails the screen.

| Support | Failed first closure | Failed first reset | Passed two cycles |
|---|---:|---:|---:|
| Stone | 100 | 0 | 0 |
| Obsidian | 0 | 55 | 45 |

For example, [2, 0, 0, stone] ended its first powered hold with air at (0, 2, 3) and an obstruction at (1, 3, 2). With [1, 0, 0, obsidian] the upper stones stayed in the face after release. The log records the first failed phase, bottom-to-top face states at its end and up to four mismatched positions. The screen ranks survivors by summed close and reset times, then close time, then gene. The [first survivor](../research/column/summary.json), [2, 0, 0, obsidian], passed both construction matrices. Other survivors have only the raw screen.

## Construction and replay

The promoted layout uses player item actions and temporary scaffolds. An initial construction trial establishes the unpowered dust connections while keeping the rest of the design fixed. A second build requires those exact connections. The check at tick 200 covers all 108 cells after scaffold removal. At each of the last three powered ticks it checks the passage and lever. At each of the last three unpowered ticks it checks the entire grid. A trial has 4,908 checks.

Each [20-tick](../research/column/best/interval-20.json) and [28-tick](../research/column/best/interval-28.json) matrix covers 12 cycles in eight rotations and reflections at origins (0, 100, 0) and (15, 100, −1). All 32 simulator trials passed, for 157,056 checks and 384 cycles. The [replay](../research/column/audit.py) reconstructed every end-of-tick grid from the traces, with 1,082,648 ordered events per matrix. It measured the last incorrect frame for each endpoint and checked that all 384 cycles gave the times above. The screen and replay measure block states. They do not establish pending tick queue equivalence, minimum safe input spacing, reload behavior, survival reach or compatibility with adjacent modules.

## Reproduce

Use Python 3.12 or later and a fresh output directory. The generator checks all three exported formats by reimporting and comparing every occupied position and state.

```sh
cargo build --locked --release -j 1 --bin redlab --example control_trace
python3 -B -m unittest discover -s research/column
python3 -B research/column/search.py .runs/column
cmp .runs/column/screen.jsonl research/column/screen.jsonl
python3 -B research/column/audit.py .runs/column/promote-0/matrix-{20,28}
```

The [20-tick](../evidence/column-20.zip) and [28-tick](../evidence/column-28.zip) Java archives also passed the independent replay. It matched all 2,165,296 ordered events, confirmed 384 cycles and found the same 6/8/10-tick timings. Use `python3 research/column/audit.py evidence/column-20.zip evidence/column-28.zip` to check them offline. To rerun the official server in fresh worlds, use the exported schematic.

```sh
d=research/column/best
for h in 20 28; do
    ./redlab verify "$d/build.schem" "$d/interval-$h.json" ".runs/column-java-$h" --matrix
done
```
