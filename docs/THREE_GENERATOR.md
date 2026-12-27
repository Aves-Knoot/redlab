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
