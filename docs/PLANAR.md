# Single-layer stone mechanics

**A 7×7 mechanism cleared the nine-cell opening, filled its 12-cell stone frame and returned to the exact closed state in an abstract replay.** Its best tested source assignment still lacked two power ports. A simpler 7×7 design had all required ports but left one exposed piston in the frame. An 8×7 design passed both mechanical checks with 11 independent ports. All use ordinary stone, sticky pistons and empty space in a single plane. These are proposals for wiring experiments. The follow-up [timing and Java tests](PLANAR_DRIVES.md) operate the exchange with external levers. Automatic wiring is still open.

[Enumerator](../research/planar/solve.py) · [All outcomes](../research/planar/results.json) · [Tests](../research/planar/test_planar.py)

## Replaying the mechanisms

| Witness | Box | Frame stones | Open after action | Actions per cycle | Drop pulses | Power sites |
|---|---:|---:|---:|---:|---:|---:|
| [Stack](../research/planar/stack.json) | 8×7×1 | 12 | 17 | 30 | 0 | 11/11 |
| [Slider](../research/planar/slider.json) | 7×7×1 | 11 | 14 | 24 | 2 | 11/11 with two pairs sharing |
| [Exchange](../research/planar/exchange.json) | 7×7×1 | 12 | 22 | 32 | 6 | 10/12 |

Coordinates are zero-based (x,y) at z=0. Each file gives its exact aperture and closed `initial` cells as [x,y,symbol]. A hash is stone, an asterisk is a head and e/w/u/d are sticky pistons facing east, west, up and down. Uppercase means extended. Apply `plan` triples in order at the current base coordinate. Plus extends, minus retracts and an exclamation mark models an immediate extension and retraction that leaves the load behind. An action count measures neither ticks nor minimum delay. `opened` counts completed actions. The first and last `outer` actions operate the outer banks.

- **Stack.** From the right, a sticky piston at (6,3) draws the nearest panel into a pocket. A piston at (5,5) parks that stone at (5,4). The rear actuator at (7,3) moves the first piston into (5,3) so it can reach the center. During closure the rear actuator pushes the retracted front actuator and the load together. It can retrieve the actuator without retrieving the stone.
- **Slider.** The (5,5) actuator slides a downward piston from (4,5) to (3,5), moving the first retrieved stone into the pocket in the same stroke. When open the piston rests at (4,5) where a frame stone would be needed. The side banks at x=0 and x=6 each use one shared signal for their two upper pistons.
- **Exchange.** A second stone temporarily fills a gap so the end pusher can move the traveling piston twice, then recover it outside the frame. A corner lift pulls the last stone into the frame. The exported orientation lacks independent power for (4,6) and (3,6). One site is enclosed and the other loses a shared source allocation.

## Bounds and interpretation

Breadth-first search explores each central pocket separately. It keys states by every occupied cell and a flag for reaching the open storage pattern. It allows up to 24 actions for the stack or slider and 36 for the two exchange variants. A push moves at most 12 contiguous stones or retracted pistons into free space. Extended bases and heads obstruct motion. A sticky retraction pulls at most one movable block. The extra drop operation is an explicit timing assumption. No short-pulse timing, moving-block races, neighbor scheduling or block placement is simulated here.

Both pulse policies are recorded. The assembly screen uses the shortest non-drop stack schedule and shortest pulse-enabled schedules for the other cores. It adds seven outer actuators for the stack and slider and tries horizontal or vertical storage at each corner, two pocket directions and four rotations. The exchange variants incorporate one or both bottom corners into the core. They vary only the upper corner assignments and four rotations. The second variant draws a filler from the side bank and moves the corner lift to the opposite side. The final replay adds stone to unused frame cells, requires nine stones when closed, air throughout the aperture when open and exact reset.

| Family | Proposed orientations | Legal replay | Individual ports | Additional shared-port passes |
|---|---:|---:|---:|---:|
| Stack | 128 | 64 | 4 | 8 |
| Slider | 128 | 32 | 0 | 8 |
| Exchange | 16 | 16 | 0 | 0 |
| Exchange with corner swap | 16 | 16 | 0 | 0 |

Of 288 proposals, 128 replayed and 20 had complete port assignments. Counts include rotations, with no symmetry deduplication. The best exchange missed two sites, the corner swap three. Failures cover these selected paths and the fixed routing model only.

A port occupies a never-swept cell inside the box, excluding empty sticky pickup positions. Its hypothetical directional output points at `target` from `source`. It can power a base directly, through stone or through the position above a base by quasi-connectivity. Indirect stone relays into the position above a piston are excluded because an update is uncertain. The model screens side effects at engagement, release and intervening settled states. It first assigns one distinct source to each base position. In a second pass it allows an identical output to serve several outer pistons that switch together. A null source marks a gap. `options` lists individual candidates before allocation. Actual signal generation, pulse width, update delivery, inputs and supports remain unresolved. No boxes here include an external controller.

## Imported control check

[Redstonepedia’s e78k-h5-41b](REDSTONEPEDIA.md) informed the pocket and stack study. Treat these layouts as control-informed research, with no originality claim. The [control replay](../research/planar/control56.json) reads its powered closed layout, fixes nonmechanical components as obstacles and substitutes a serialized panel plan. All stone, sticky piston and head positions and base extension states agree with the [captured Java trace](../evidence/controls.zip) at ticks 0, 38 and 59 for the first position. This checks three endpoint projections only. It omits the auxiliary lamp pulses, intermediate movement order and redstone network. The control is excluded from the table. The 63 control uses logs and a regular piston outside this grammar.

## Reproduce

Use Python 3.12 or newer from the repository root. The tests regenerate all five JSON files and check them byte for byte.

```sh
python3 -B research/planar/solve.py .runs/planar
python3 -B -m unittest discover -s research/planar
```
