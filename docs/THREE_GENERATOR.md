# Generating the full stone face

The [three-study generator](../src/three.rs) combines the [one-column mechanism](COLUMN.md) with the [folded downward double](EXTENDERS.md). The search builds a new schematic in memory for every setting. Its only use of the project's [plain-three reference](../discoveries/plain-3x3/layout.json) is a regression test for identical dimensions and block states. It takes no imported 3×3 designs as input.

Three upward pistons provide the lowest row. Two downward doubles at x = 2 and 4 each control one end of a two-high adhesive carrier behind the other six stones. The middle column rides on whichever carrier shares its material. A folded upper dust bus drives the lamps and delayed piston inputs. A second path feeds the release circuit and descends around the right side to the three lower pistons. The front is stone at z = 3, x = 2–4 and y = 2–4 while closed. The reverse side reveals adhesive blocks. The box is 7×9×4 with 93 occupied cells, far above the compact target.

## Search limits

The left and right north-facing repeaters and the west-facing feed each take delays 1 through 4. Each of the 64 triples is tested with the split after one or two columns, starting with either honey or slime. Two uniform controls use all honey or all slime. Moving a nominal split within a uniform carrier changes no blocks, giving six unique arrangements and 384 total layouts. Geometry, dust shapes, observers and the input position are fixed.

Each candidate undergoes Tickwright placement and scaffold removal, a complete resting grid check at game tick 440, and two 20-tick-on, 20-tick-off cycles. The last two powered ticks require all nine stones. The final powered tick checks the lever. The last unpowered tick checks all 252 initial states including air. The guard also rejects observed nonair writes outside the operating box. Times used to rank passes are the last writes in the face and backing region, taking the slower cycle for each direction and counting the input tick as 1. Ties on summed time break by closure time, opening time, then the route key.

## Replay

Run from the repository root with a fresh output path.

```sh
cargo test --locked --release -j 1 three::tests
REDLAB_WORKERS=4 cargo run --locked --release -j 1 -- three-study .runs/three
```

The in-process search accepts 1–8 workers and defaults to available parallelism capped at eight. Contiguous chunks are joined in input order. Compare `screen.json` across worker counts for deterministic results. Each entry preserves the score and first failure or an error. The summary also records elapsed screen time and worker count. If there are passes, `best/` contains the first ranked layout, materials, three round-trip checked exports and 12-cycle protocols for two intervals. The timing search is a single-orientation simulation screen. Run further matrices separately.

```sh
d=.runs/three/best
for h in 20 28; do
    ./redlab validate "$d/build.schem" "$d/interval-$h.json" ".runs/three-matrix-$h" --matrix
done
```

## Measured search

An [eight-worker run](../research/three/assembly/summary.json) took 9.11 seconds. [All 384 trials](../research/three/assembly/screen.json) returned scores, eight passed and none reported unsupported components. The first ranked survivor uses two honey columns and one slime column. The [independently assembled prototype](../discoveries/plain-3x3/layout.json) uses one honey column and two slime columns. Both use delays 1, 2 and 2 for the left, right and side repeaters. Keep their evidence separate.

An earlier 8×9×5 prototype used 111 blocks and ran separate lines to the left controller. Sharing the upper wire path and folding the descending path reduced this to 7×9×4 with 93 blocks. A single uniform adhesive assembly did not solve retraction. The lower bank drives the floor stones directly. Slime and honey remain visible behind the closed face, so even a successful full cycle leaves the seamless requirement unresolved.

## Which selection method finds a working timing?

The [complete measured table](../research/three/assembly/screen.json) makes it possible to compare policies retrospectively. Of 384 layouts, 256 first failed at tick 459 during the initial closure check and 120 first failed at the tick 480 reset. Eight survived both cycles. The passing triples in left, right, feed order were (1, 2, 2) and (2, 2, 1), each paired with any of the four split carriers. Neither uniform carrier worked. One [assembled variant was verified in Minecraft](PLAIN_AUDIT.md).

The [policy replay](../research/three/assembly/policies.py) uses 256 seeds per method, with identical first eight proposals for each shared seed. Each run can query 32 unique designs. A proposal receives only its own score. A complete pass ranks first, then the fraction of checks matched, with older ties retained. Local mutates one field of the best design. Population mutation picks a parent from the top eight. Crossover joins two elites at a random field boundary and mutates one field half the time. Each mutation changes either the carrier assignment or one repeater setting. All methods draw a random unused design at proposal 17 and after 16 consecutive duplicate proposals.

| Policy | Runs with a hit by query 16 | By query 32 | Average queries until first hit, capped at 32 | Duplicate proposals |
|---|---:|---:|---:|---:|
| Random | 78 | 122 | 23.53 | 0 |
| Local mutation | 121 | 190 | 19.09 | 27,203 |
| Population mutation | 71 | 158 | 23.00 | 1,177 |
| Crossover with mutation | 60 | 147 | 24.14 | 3,087 |

The [results](../research/three/assembly/policies.json) favor local edits on this timing task with cached duplicates. They do not establish that local search finds tighter boxes. This replay uses the same 384 measurements throughout, including repeated encounters with working keys across runs. It does not measure real-time cost, independent Minecraft acceptance or generalization to other topologies. No neural network is trained.

```sh
python3 research/three/assembly/policies.py
python3 -B -m unittest discover -s research/three/assembly
```
