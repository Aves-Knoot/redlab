# Folding the plain 3×3

The shallow design saves one layer of depth, 63 units of volume and 16 placed blocks relative to the [original assembly](../discoveries/plain-3x3/layout.json). It still closes with **nine stone panels** and opens with the same twelve stone frame cells and three-block-wide passage. A second design needs one fewer column for its wiring. Both retain the two adhesive carriers behind the upper six panels and all seven sticky pistons. These are derivatives of the local assembly. No outside record layout supplied a mechanism.

## Vanilla verification

Both designs passed the full ordered comparison with the Java 26.3 server. Each used one ordinary lever for 384 cycles across eight transforms, two positions and two input intervals. The captured schematics and protocols match the saved generator outputs. The 189-volume door reduces the original 252 volume by 25%. Neither design conceals its closed backing from the rear.

| Build | 20-tick interval | 28-tick interval |
|---|---|---|
| [Shallow](../discoveries/folded/shallow/build.schem) | [192 cycles](../evidence/shallow20.zip) | [192 cycles](../evidence/shallow28.zip) |
| [Narrow](../discoveries/folded/narrow/build.schem) | [192 cycles](../evidence/narrow20.zip) | [192 cycles](../evidence/narrow28.zip) |

## Simulator results

| Design | X×Y×Z | Volume | Open blocks | Closed blocks | Cells ever occupied | Close | Clear opening | Restore frame and reset |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Original | 7×9×4 | 252 | 93 | 100 | 108 | 7 | 8 | 10 |
| Narrow | 6×9×4 | 216 | 84 | 91 | 99 | 7 | 8 | 10 |
| Shallow | 7×9×3 | 189 | 77 | 84 | 92 | 6 | 8 | 10 |

Timing counts game ticks from the lever action, starting at one. Each time is the first tick after the last failed end-of-tick observation within the phase. Both derivatives clear all nine aperture cells and the rear approach by tick eight. The frame finishes returning two ticks later. The swept count includes all positions occupied by any block from the settled start through every write, excluding temporary construction supports. Volume is the full bounding box around those positions. The original comparison uses the [plain assembly audit](../scripts/plain_audit.py).

These tests target Java 26.3 in TickWright. Physical player reach and persistence of these variants are untested. The adhesive backing is exposed on the rear face when closed. The smaller box and faster local closure establish an improvement within this design family only.

## What changed

Both variants take the original lower three lifts, side jambs, stone faces and honey/slime split from the saved layout. The [generator](../src/folded.rs) rebuilds the power paths with ordinary redstone dust, supports, repeaters, lamps and observers. It preserves the upper actuators' two-block stroke.

- **Narrow** moves the right-hand stair to the left side, inside the former footprint. Replacing the lower left corner loop by a dust endpoint directly under its observer frees the space for that descent. The earlier corner stub failed the screen. Of 32 combinations of the two lower terminations and two independent repeater settings, one passed. It uses repeater delays 1 and 2 on the left and right respectively, with the original two-tick feed and lever at (5, 8, 2).
- **Shallow** turns the two upper delay paths outward. Each observer now watches a lamp at its own edge. A central lever at (3, 8, 1) drives the upper pistons and separate upper and lower dust branches. A wire on one visible jamb starts a staircase to the bottom rail. The short branch on the opposite side supplies a necessary update during retraction. Removing that branch left slime in the passage at tick 480. Four of 128 controls passed. All four used two-tick repeaters on both sides and the return branch. Both descent directions worked, with or without an extra corner wire and support. The selected left descent omits those two redundant blocks.

Every route was tested with placement and two cycles at 20 ticks per lever change. No run was unsupported. Within each family the program orders successful proposals by occupied blocks, closure plus reset time and deterministic route key. It learns only the initially unspecified connections of unpowered dust, then rechecks every cell against the fully specified layout. For each family it exports the first design that passes the matrix.

## Test and reproduce

The original warmup of 440 ticks includes item actions and removal of the temporary foundation. Every cycle requires stone in all nine cells at each of the final two closed ticks, the powered lever at the closed endpoint and a complete reset at the open endpoint. The shaft spans X and Y from 2 through 4, at Z = 3 in Narrow and Z = 2 in Shallow. Checks move with the model under rotation and reflection. A separate replay of actual writes checks the backing, open frame, clear approach, identical settled closed state and whole-grid reset. Escapes outside the operating box fail the scorer even between samples.

Run from the repository root with a fresh directory.

```sh
cargo run --release --locked -j 1 -- folded-study .runs/folded
for family in shallow narrow
do
  path=".runs/folded/$family"
  for interval in 20 28
  do
    cargo run --release --locked -j 1 -- validate "$path/layout.json" "$path/interval-$interval.json" "$path/check-$interval" --matrix
  done
done
```

Each finalist ran 12 cycles per trial, at both intervals, eight rotations and reflections, and origins (0, 100, 0) and (15, 100, −1). That makes 32 trials and 384 cycles per design. The Shallow trials matched 86,592 checks and the Narrow trials matched 97,920. The sweep emits `screen.json`, `rejected.json` and `summary.json`. Each family directory contains the selected layout, protocols, material list, round-tripped Sponge, Litematic and structure files, and `matrix.json`. Its five timing entries are closure, aperture clearance, approach clearance, frame restoration and full reset.
