# Two switches without a vibration sensor

A pair of torches lets the same switch operate the left bank and the ceiling. The other switch runs the floor, including the traveling piston that retrieves the center stone. The **7×9×1** build opened all nine cells and reset in 12 vanilla Java 26.3 cycles. It still needs **36 clicks to open and four to close**. Both the size and the [input rule](THREE_RECORDS.md) prevent a record comparison.

[Layouts and schedules](../research/passive/cascade.py) · [Timing search](../research/passive/cascade_search.py) · [Tests](../research/passive/test_passive.py)

| Trial | Test levers | Clicks per cycle | Java cycles | Matching events |
|---|---:|---:|---:|---:|
| [Independent ceiling](../evidence/exchange-cascade.zip) · [scores](../research/passive/cascade.json) | 3 | 46 | 12 | 153,588 |
| [Shared ceiling](../evidence/exchange-twin.zip) · [scores](../research/passive/twin.json) | 2 | 40 | 12 | 184,224 |
| [Copied closing signal](../evidence/exchange-echo.zip) · [scores](../research/passive/echo.json) | 2 | 46 or 50 | 24 | 498,057 |

The first two trials used two origins and two spacings. The last used eight scripts at one origin. Each fixture ran three cycles without rebuilding. The two-lever design has 50 occupied positions when closed and 44 when open. Neither count replaces the 63-cell bounding volume.

## Layout

View along Z. Lowercase e, w, u and d identify retracted sticky pistons by direction. Capitals mark extended bases and asterisks are heads. L and l are live and inactive levers. O marks an observer, R a dropper, X obsidian, # stone, t a torch and + dust.

```text
Y   Closed    Open
8   #t+++..   #t+++..
7   t.DDD..   t.ddd..
6   #X***OR   #X###OR
5   L#####O   l#...#O
4   E*###.w   e#...#w
3   E*###.w   e#...#w
2   Ou#*.w.   Ou###w.
1   #uOULO.   #uOulO.
0   ..OOOO.   ..OOOO.
    0123456   0123456
```

Start with the [five-switch rig](GLIDE.md). An observer at (0,2) watches the left bank above it and powers the stone beside the lift. Three more observers at (4,0), (5,0) and (5,1) carry changes of the floor lever to the west-facing piston at (5,2). This removes two switches. The lower two right pistons can now rest retracted at closure. The right bank still pulses when a ceiling piston moves.

The other change replaces the ceiling switch. The left lever powers stone at (0,6). A torch above it drives stone at (0,8), whose wall torch feeds dust across the three downward pistons. Short pulses operate the left bank without reaching the ceiling.

In the first cycle of the 24-tick spacing trial, the left lever changed 18 times. The wall torch switched only at ticks 4, 191, 197 and 222. The center stone left (3,4) at tick 142. At ticks 147 and 148 the driver toggled the floor lever while the slider was transferring its load. This triggered another slider stroke without raising the floor piston into the transfer. The longer left pulse at ticks 188–194 also operated the ceiling and right bank, eliminating a separate pair of floor clicks. Tick 218 was the open checkpoint and tick 272 the reset checkpoint.

## Can the two switches share a signal?

The [closing experiment](../research/passive/cascade_search.json) sent one sequence of clicks to both switches with a fixed offset of zero through eight game ticks, in both orders. On a tie the copy acts first. The search tested up to seven source clicks over 42 ticks and kept at most 160 worlds per tick. Eight runs reached the closed grid. The two zero-delay runs use the same times with opposite order within each tick. All eight passed continuous Java replay after the normal opening.

For example, starting from the open checkpoint, toggle the left lever at ticks 1, 9, 12, 13 and 17. Toggle the floor lever two ticks later each time. These ten actions close the door. The shorter independent closing schedule needs only four actions. The advantage of the longer schedule is that one signal could supply both switches if a physical delay and driver fit.

The [opening experiment](../research/passive/cascade_opening.json) tried these eight offsets and orders on five parts of the opening sequence. Each part started at a preset checkpoint. No trial reached its next target within eight source clicks, 34 ticks and a limit of 110 worlds per tick. The search pruned 84,264 branches across 216,845 simulated transitions. It could miss different intermediate states, longer paths and alternatives discarded by the limit. The next experiment should test whether a short pulse can be filtered out on one branch during opening.

The simulator and server agreed on ordered events and per-tick piston power masks. Each replay also checked settled grids, the stone frame, passage collision and exact reset. The test harness places starting piston states and supplies the clicks. It does not construct a physical signal splitter, test survival assembly or validate visibility in a completed hallway. The absence of vibration sensors removes one known interference mechanism. Other disturbances and reloads remain untested.

## Reproduction

Build the release examples first. The search checks for a STOP file in its output directory between trials. For live trials follow the [server setup](CONTROLS.md) and use a new output directory with the archive option in place of replay.

```sh
python3 -B research/passive/cascade_search.py .runs/cascade-search
for mode in cascade twin echo; do
    python3 -B research/passive/verify.py ".runs/replay-$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
done
```
