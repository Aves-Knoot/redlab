# Opposed piston stacks in a 6×9 plane

**Two double extenders and a mobile parking piston clear the center row in a 6×9×1 mechanical layout.** The Tickwright test used five command sequences across fourteen levers. It completed 36 cycles with a nine-stone closure, an empty opening, a twelve-stone open frame and exact return to the starting grid. The levers and their supports occupy two additional layers, giving a tested box of **6×9×3, volume 162**. A self-contained 54-volume door remains open.

[Mechanical layout and actions](../research/alternative/mechanism.json) · [Test fixture](../research/alternative/fixture.json) · [Measurements](../research/alternative/results.json) · [Generator](../research/alternative/split.py)

## Why two stacks help

The 7×7 [exchange](PLANAR3.md) temporarily replaces a frame stone with a piston. This design splits the center row across two vertical stacks and a right wall piston. Only one of the parking pistons moves between lanes. The diagram looks into the piston plane. Coordinates start at the lower left. A hash is stone. Lowercase letters identify retracted sticky pistons facing down, up or west. The uppercase W and star mark an extended west-facing base and its head.

```text
y   closed    open
8   ..d...    ..d...
7   .dd...    .dd...
6   ....w.    .###w.
5   ####.w    #...#w
4   ####.w    #...#w
3   ####.w    #...#w
2   ...w*W    .###ww
1   .uu...    .uu...
0   .u....    .u....
    012345    012345
```

The lower stack at x=1 pulls down the bottom stone and parks it to the right. The upper stack at x=2 works in the opposite direction and also parks its first stone to the right. Each stack can now reach a second stone. After both finish, the piston at (5,2) pulls the lower parking piston from (3,2) to (4,2). A second pull by that same parking piston shifts the stored stone from (2,2) to (3,2). The piston at (2,1) can then store the last bottom stone at (2,2). The upper-left and three right-side pistons complete the frame.

## Command search

The generator reuses the [planar movement rules](PLANAR.md), including sticky piston drops. The two addresses of each movable front receive the same commands. Six initial groups operate the fronts, parking pistons, rear bases, relocated parking piston, five single-stroke panels and the initially extended shuttle. The shuttle alone starts powered. Enumerating every partition of the other five groups produces 52 ways of assigning common commands. Each actuation of one member also reaches every other site in its group. An empty cell or a head contributes no actuator. Reject redundant power transitions, obstructed strokes, escapes, incorrect opening and incomplete reset.

Two partitions completed the mechanical cycle. The six-group baseline retains separate commands. The five-group winner combines the front pistons with the relocated parking piston. The identifiers in the result file label set partitions in encounter order. The mechanism file lists actual positions for each label. The winner uses 58 serialized mechanical actions over 24 timed stages. Sharing increases lever uses from 66 to 88 per cycle with fourteen levers. The design has 12 physical pistons, 15 powered positions and five command sequences. It needs more physical power positions than the exchange.

## Tickwright checks

The [batch adapter](../examples/control_trace.rs) initializes raw states with four settling ticks. Behind each selected site is a south-facing lever on stone. The test uses native lever actions. Every nonair write recorded during operation must remain in bounds. Each deadline compares all occupied cells, including pistons, supports and lever states, to the mechanical and control grids. The aperture spans x=1–3 and y=3–5 throughout the entire depth. No control or support occupies the passage. The full frame check covers the piston plane only.

- **Orientation and ordering.** Both mechanical winners passed one cycle with descending y then descending x use order in the illustrated orientation. The other 14 trials across four rotations and two use orders missed at least one checkpoint or initialization requirement.
- **Lever omission.** With either schedule the control for (5,3) or (5,4) could be removed singly. Removing both failed. No other tested single omission passed. The initially powered shuttle control was retained. The finalist omits (5,3).
- **Repeated operation.** Twelve trials used two origins, three intervals (4, 6, 8 game ticks), two pulse lengths (1, 2) and three cycles each. Ten matched all 72 deadlines. Both 4/2 trials missed stages 16 and 17 in every cycle. Every trial matched stage 15 (open) and stage 24 (closed). The shortest passing schedule checks opening at tick 60 and reset at tick 96. These are scheduled deadlines.

## The remaining in-plane obstruction

An optimistic power screen tested every direction from each cell outside the mechanical sweep, including transient push states. It permits direct signals, propagation through stone and quasi-connectivity, ignoring unwanted activations and update delivery. In the illustrated orientation no such fixed directional source can reach the bank piston at (5,3) in the sampled states. Each quarter-turn has at least one inaccessible site. Omitting the corresponding external lever works because another external lever can reach the bank. This excludes only the tested fixed-source strategy for this motion. Mobile emitters and alternative paths remain untested. The original three-layer diagnostic has no placement, hallway, visibility, reload or vanilla result. A [two-layer follow-up](PASSIVE.md) used eleven real levers and passed 36 Java endpoint cycles, with the same two missed deadlines at the shortest two-tick-pulse setting.

## Reproduction

Run from the repository root using Python 3.12+ and a fresh output directory. The tests regenerate all three files and compare them byte for byte.

```sh
cargo build --release --locked -j 1 --example control_trace
python3 -B research/alternative/split.py .runs/opposed
python3 -B -m unittest discover -s research/alternative
```
