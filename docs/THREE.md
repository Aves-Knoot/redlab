# Bounded 3×3 door motion

**652 of 8,232 generated layouts closed all nine cells and reset in at most 12 serial piston strokes in a restricted mechanical model.** The search returned two example sequences. Each restored every block and piston on four replays. Neither example has wiring, construction evidence, an authoritative Minecraft test or a seamlessness determination. The historical 56-volume target remains a research reference. See [category evidence](RECORDS.md).

[Configuration](../research/three/sub56.json) · [Complete results and step diagrams](../research/three/results.json) · [Movement and breadth-first search](../research/three/src/motion.rs)

## What fits

The layout generator uses a vertical 3×9×1 lane. It puts one bank of sticky pistons below a three-row aperture and one above. One bank has a single piston stage and one stored row. The other has two stages and two stored rows. Both assignments are searched. In the open state the nine rows consist of three piston levels, three payload levels and three clear levels. Wider or taller boxes leave space around the lane.

| Allowed box | Volume | Lane origin (x,y,z) | Cells outside lane | Space on both sides |
| --- | ---: | --- | ---: | --- |
| 5×11×1 | 55 | (1,1,0) | 28 | Yes |
| 6×9×1 | 54 | (1,0,0) | 27 | Yes |
| 4×13×1 | 52 | (0,2,0) | 25 | No |
| 5×10×1 | 50 | (1,0,0) | 23 | Yes |
| 5×5×2 | 50 | No vertical fit | — | — |
| 7×7×1 | 49 | No vertical fit | — | — |

All six boxes were checked. The four fits reuse the identical local transition graph because nothing outside the lane participates in this model. Additional space may be needed for walls, support, an input, power and updates. A side wall that sticks to the payload could invalidate a sequence. The two exclusions apply only to this nine-high grammar. They say nothing about sideways, offset or multilayer mechanisms. The [earlier endpoint test](SOLVERS.md) used a centered aperture and a bound on net displacement. Here the aperture starts at local row 2 or 4, and the limit applies to total operations.

## Recovered sequences

Coordinates below are relative to the lane origin, starting at zero. Read the diagrams from the top down. The JSON records rows in increasing y order. A dot denotes air, S stone, L slime, H honey, ^ an upward sticky piston and v a downward sticky piston. U and D in the trace denote extended bases and * marks a piston head.

```text
y    fewest pistons    stone floor and ceiling
8         .v.                    v..
7         .v.                    v..
6         SHS                    LLL
5         SHS                    SSS
4         ...                    ...
3         ...                    ...
2         ...                    ...
1         SLS                    SSS
0         .^.                    ^^^
```

- **Three pistons, eight strokes.** Twelve occupied cells when open. All piston actions lie at x=1. Extend at y=0, 8 and 6 to close. Retract at 0, 6 and 8. Extend and retract at 7 to recover both upper rows. The upper front piston itself moves between 7 and 6. Slime and honey meet in the closed doorway.
- **Five pistons, twelve strokes.** Fourteen occupied cells when open. Extend the three lower pistons from left to right, then extend the upper pistons at (0,8) and (0,6). Retract the three lower pistons in the same order, then retract (0,6) and (0,8). Extend and retract (0,7). The exposed floor and ceiling return to stone. The upper row of the closed door contains slime.

The five-piston example is worth testing first because it puts both stages near one side and keeps sticky blocks away from the open passage. A concrete next experiment is to actuate just that upper train through its side, checking for unwanted quasi-connectivity, adhesion and updates at the relocated piston. The lane alone cannot establish that a power path fits.

## Search contract

1. Choose the bank order, one of four single-stage drive masks and one of three double-stage masks. Bit 0 selects x=0, bit 1 selects x=1 and bit 2 selects x=2. Both levels of the double stage use its mask. Choose three rows independently from seven material patterns. This gives 2 × 4 × 3 × 7³ = 8,232 initial layouts without symmetry reduction.
2. From each open layout, breadth-first search settled states in ascending base position order. One action toggles a single sticky piston at its current coordinate. A moving set includes forward obstructions and the rear and lateral movable neighbors of moving slime or honey. Slime and honey do not adhere to each other. An extended base, a head or the active piston cannot be pushed. Reject moves leaving the lane or moving over 12 blocks. Empty extensions and empty retractions are allowed. Exclude blocked pulls, block dropping, short pulses, entities, simultaneous actions and moving-block interactions. All controls are independent abstractions without redstone power, timing or version-specific behavior.
3. Deduplicate by the entire lane and whether the aperture has ever contained nine payload blocks at once. Require an exact return to the original open lane after closure. Keep the shortest full cycle found for each layout. The depth limit counts extensions and retractions separately. A per-layout state cap is reported independently of depth exhaustion.
4. Rank one example by piston count, strokes, adhesive payload count and adhesive count on the open floor and ceiling. Rank a second by the latter surface count, total adhesive payload count, pistons and strokes. Break ties by enumeration order. Replay both full paths four times through the same movement function. The trace records one cycle for each.

Of 701,732 states stored across the separate searches, each included a phase flag. There were 7,580 layouts with no cycle in the stroke budget and zero state-cap interruptions. Twelve successful layouts returned stone along both horizontal edges of the passage. None of the all-stone payloads completed a cycle. These restrictions apply only to the supplied finite grammar. No impossibility claim about vanilla Minecraft follows. The movement rules are an abstract approximation informed by [Tickwright's 26.3 piston resolver](https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/crates/engine/src/blocks/piston.rs). The search runs without a redstone simulator.

## Reproduce

From the project root, use Rust and Cargo as described in the [main guide](../README.md). This isolated package uses only the existing project's dependency families with its own lockfile. The command prints JSON to stdout. The release tests regenerate the entire checked-in result, including each action and diagram, and cover adhesion, collisions, the push limit, an insufficient stroke budget, the state cap and an incomplete reset.

```sh
cd research/three
cargo test --locked --release -j 1
cargo run --locked --release -j 1 -- sub56.json
cargo fmt --check
cargo clippy --locked --release --all-targets -j 1 -- -D warnings
```

On 2026-12-27 UTC the single-threaded release executable on the Intel i5-8257U MacBook Pro took 0.70 seconds wall time, 0.63 user seconds and 2,322,432 bytes maximum resident memory in one `/usr/bin/time -l` run. This measurement includes JSON output and excludes compilation. Other builds were active. Treat it as one short abstract search measurement, separate from full simulation or steady-state throughput.
