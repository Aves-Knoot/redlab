# Carrying the side signal into a four-stone floor

One lever now moves seven panels without vibration sensors in **6×9×1**. A separate mechanism clears all nine. That version needs six scripted switches, including one in front of the mechanism, and occupies **6×9×2**. Neither meets the [record requirements](THREE_RECORDS.md). The earlier [three-switch design](COUPLED.md) still has the better control count for all nine in this size range.

The useful change is the connection between the upper and lower mechanisms. The bottom of the side bank now contains an observer. It fires when the piston above it changes state. A floor piston handles the lower right stone that previously needed the observer's position. This gives a way for an upper signal to reach the floor within the same layer.

## Java 26.3 tests

Each case ran three uninterrupted cycles from a preset closed grid. Every layout was tested with stone and quartz panels at two origins. All tested cases matched the simulator on ordered events, sampled piston power, intermediate checks specified by the grader and full grid deadlines. The server checked idle deadlines, static issues, entities and passage collision. No entity was detected at the sample times.

| Test | Box with test controls | Switches | Clicks to open / close | Clear cells | Cycles | Events |
|---|---|---:|---:|---:|---:|---:|
| [Internal lever](../research/passive/arc.json) | 6×9×1 | 1 | 1 / 1 | 7 | 12 | 65,352 |
| Wall lever on note block | 6×9×2 | 1 | 1 / 1 | 7 | 12 | 65,664 |
| Repeater into the same face | 6×9×3 | 1 | 1 / 1 | 7 | 12 | 66,048 |
| Two ceiling controls | 6×9×1 | 2 | 14 / 6 | 8 | 12 | 97,932 |
| [Four lower stones](../research/passive/ferry.json) | 6×9×2 | 7 | 28 / 16 | 9 | 24 | 167,436 |
| [Automatic left transfer](../research/passive/ferry_auto.json) | 6×9×2 | 6 | 30 / 16 | 9 | 24 | 183,120 |

The wall lever and repeater drive the same note block at (5,6,0) in separate installations. The internal lever hangs directly below an observer. These are three distinct input arrangements. The seven- and eight-panel tests required the server to report a blocked passage throughout. All six layouts filled the twelve frame positions at the end of the opening sequence.

## What changed in the 54-cell plane

The diagrams face the mechanism. Lowercase d, e, w and u are sticky pistons facing down, east, west and up. W and * are an extended piston and its head. The ordinary piston p faces west. L is a lever, O an observer, D a dropper, G glass, # stone, + dust and < a repeater facing its input to the east.

```text
      One lever      Two levers      Six levers
Y   Shut   Partial  Shut   Partial  Shut   Open
8   .++++# .++++#   Gd#<<# Gd#<<#   Gd#<<# Gd#<<#
7   .ddGGO .ddGGO   LddGGO LddGGO   LddGGO LddGGO
6   ...#.L .###.L   e...wL e###wL   e...wL e###wL
5   ####*W #...#w   ####.w #...#w   ####.w #...#w
4   ####*W ###.#w   ####.w #.#.#w   ####.w #...#w
3   #####O #...#O   #####O #...#O   ####.O #...#O
2   .....O .###.O   .....O .###.O   e....p e###.p
1   +uuuOO +uuuOO   +uuuOO +uuuOO   Ouuuu. Ouuuu.
0   #ODOOD #ODOOD   #ODOOD #ODOOD   OLuLLG OLuLLG
    012345          012345          012345
```

In the [single-lever layout](../research/passive/arc.py), the middle side piston at (5,4) triggers the chain below it. The right and middle floor pistons extend on tick 9 and the left one on tick 11. All writes finish by tick 15. The repeater rig shifts those floor strokes and the last write by one game tick. The two blocked stones are (1,4) and (2,4). Unlike the [earlier sensor circuit](FORKED.md), this connection does not listen to nearby vibrations.

The double extender from the [opposed stacks](UPPER.md) retrieves (1,4). Its original schedule fires the floor four times, leaving the bottom row in the opening. In [1,000 wiring trials](../research/passive/arc_search.json) all missed the first opening. A second search added two actions on the right switch at distinct unoccupied ticks from 1 to 52. Seven of 861 pairs passed three cycles, 755 missed opening and 99 caused out-of-bounds motion. The Java trials used ticks 16 and 20. The resulting five floor strokes per piston open the lower row. The center remains fixed.

## Recovering the center

The [floor search](../research/passive/ferry_search.py) models four loose stones and seven pistons. A breadth-first search visits settled grids with independent actuator commands. It allows sticky drops and treats the ordinary piston as a single push. The [witness](../research/passive/ferry_search.json) uses 15 opening and seven closing actions, visiting 2,911 and 2,307 states respectively including queued states. These counts refer to the lower mechanical model. The [wired test schedule](../research/passive/ferry.py) also has to handle adjacent pistons, pulse widths and the upper bank.

1. Pull the three bottom panels down. Shift all three stones east, then retrieve the first one with the left piston. The gap under the center lets a vertical double extender take the center panel down two blocks.
2. Lift the rightmost displaced stone to (4,3), filling the vacant frame position. All nine passage cells are now empty.
3. On closing, raise two floor stones and retrieve the right frame stone. The observer at (5,3) reads the upper side piston and powers the ordinary piston at (5,2). Its westward stroke moves two stones back under the opening. The two final vertical strokes restore the nine panels.

In the six-switch arrangement an observer at (0,0) watches the lever to its east. Its changes trigger the observer above and drive the left transfer. The first three floor switches now start together. The six-tick spacing trial moved the center out on opening tick 108 and restored it on closing tick 69. The last writes occurred on ticks 135 and 70. These times count each transition's first action as tick 1.

**The external control is essential to the tested sequence.** The drawing shows Z=1. In front of it a lever at (2,2,0) stands on stone at (2,1,0). The same lever operates the front of the double extender at two heights. Both external cells count. The lever occupies a hallway floor position. The tests cover the frame in the mechanism plane only. The test scripts include simultaneous inputs, short pulses and preset states. Placement, survival operation, reloads, complete hallway visibility and other orientations are unverified.

## Failure controls and replay

In simulation replacing the observer under the right bank with stone preserved the first opening and failed the first closure at both spacings. Replacing the left observer at (0,1) with stone failed the first opening. A sticky substitute for the ordinary piston passed at both spacings. In 28 further trials of the automatic left transfer, the east-facing observer worked at spacings 6–10 and a lamp worked at 8–10. Neither a dropper nor stone worked at any sampled spacing from 4 to 10. Only the observer at 6 and 9 was promoted to Java.

Build the release examples first. Use a new output directory. The timing search checks for STOP beside its output between groups. The floor search checks inside its directory during graph exploration and before and after the 34-case trace batch. For a new Java capture replace the replay arguments with `--archive` and a new archive path.

```sh
set -e
out=$(mktemp -d)
python3 -B research/passive/arc_search.py "$out/arc_search.json" --workers 3
cmp "$out/arc_search.json" research/passive/arc_search.json
python3 -B research/passive/ferry_search.py "$out/floor"
cmp "$out/floor/report.json" research/passive/ferry_search.json
for mode in arc ferry ferry_auto
do
    python3 -B research/passive/verify.py "$out/$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
    cmp "$out/$mode/report.json" "research/passive/$mode.json"
done
```
