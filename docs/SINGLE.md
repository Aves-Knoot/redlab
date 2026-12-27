# All nine panels in a single layer

**Six levers, 30 clicks per cycle, 8×7×1 including supports.** The smaller test box comes from moving the two remaining side switches onto an extra column in the door's plane. The [two-layer version](PASSIVE.md) uses fewer clicks. All three new rigs still need external timing, so none is a record candidate.

| Layout and Java evidence | Box | Occupied closed, with heads | Levers | Clicks per cycle | Passed cycles | Ordered events |
|---|---|---:|---:|---:|---:|---:|
| [Seven pistons on one bank](../evidence/exchange-linked.zip) | 7×7×2 | 52 | 5 | 28 | 36/36 | 260,712 |
| [Side column](../evidence/exchange-single.zip) | 8×7×1 | 46 | 8 | 34 | 18/18 | 93,708 |
| [Two shared corners](../evidence/exchange-paired.zip) | 8×7×1 | 50 | 6 | 30 | 18/18 | 122,472 |

## How the six-lever rig works

Closed view along Z, with X increasing east. Letters E, W, U and D are sticky pistons facing the named directions. Asterisks are heads, dots are air, hashes are stone. L is a lever, G glass, O an observer, R a repeater and + dust.

```text
6  #++DDL..
5  L##**DG.
4  E*###*LL
3  E*###*WG
2  E*###.W.
1  #R#*#WWL
0  ##LUOU.G
   01234567
```

The [fixture generator](../research/passive/single.py) moves the lower and upper side levers to (7,1) and (7,4) on glass. Glass at (6,5) isolates the ceiling lever at (6,4) from the downward piston at (5,5). With a stone support there, the simulator left the center panel in the aperture. One floor lever at (5,6) handles both the upper right panel and the storage stroke. Delaying the side stroke until stage 18 means the stone at (5,3) waits one stage before pushing the row into place.

At the top left, two dust segments take power from the ceiling lever's support. At the bottom left, a repeater facing east emits west into stone below the lowest left piston. This piston now cycles several times as the bottom mechanism operates. Feeding the stone with dust instead left the wrong panel positions in simulation. A one-delay repeater passed every chosen deadline. The two-delay setting missed the stage 13 deadline with seven- and eight-tick stages in a simulator check.

For eight-tick stages the first cycle is below. All coordinates have Z = 0. Use the fixture for exact ordering within a tick.

| Lever | Ticks |
|---|---|
| (2,0) | 1, 9, 33, 37, 40, 57, 58, 73, 74, 121, 122, 129 |
| (0,5) | 1, 121 |
| (7,1) | 9, 17, 65, 66 |
| (7,4) | 25, 113 |
| (5,6) | 25, 49, 81, 105 |
| (6,4) | 36, 39, 81, 89, 97, 98 |

## Keeping the second layer

The [five-lever variant](../research/passive/linked.py) extends the existing five-piston circuit to the right with two more pieces of dust. Power through the stone under the first piece starts the downward piston extended. The rightmost piston can remain extended via quasi-connectivity. Switching the bank back on at stage 18 left it retracted in simulation. Moving that action earlier lets an existing observer pulse update it. With eight-tick stages the shared lever switches off at tick 25 and on at 105 or 106. Both timings passed.

## Verification

The [server checks](PASSIVE.md#independent-checks-and-limits) covered 936 full settled grids, including 72 open passages and 72 exact resets. Every ordered event and per-tick piston power mask agreed between Java 26.3 and Tickwright. Each rig ran three cycles per case, at two origins and three stage durations. The five-lever rig also tested two relative timings. Setup uses preset states and the harness supplies all clicks. These tests do not cover ordinary placement, player reach, an automatic controller, angled visibility, quartz replacement, reloads or other orientations. Removing two occupied cells from the 56-cell box would do nothing to its volume. The full sweep must lose a row or column, or change shape.

Run from the project root with the [pinned tools](../THIRD_PARTY.md) and fresh output paths. For new server runs replace the replay option with an unused archive path and --archive.

```sh
cargo build --release --locked --example control_trace --example planar_drive
for mode in linked single paired
do
  python3 -B research/passive/verify.py ".runs/replay-$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
  cmp ".runs/replay-$mode/report.json" "research/passive/$mode.json"
done
python3 -B -m unittest discover -s research/passive
```
