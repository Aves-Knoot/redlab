# Two sticky pistons move a 2×3 door

**384 cycles passed on Minecraft Java 26.3.** The six opening cells reached the exact closed pattern after three game ticks and were all air after one opening tick. Both measurements include the lever tick. Every cycle restored the 28-block starting state. The 6×6×1 operating box includes a stone floor, one lever and all wiring.

[Build schematic](build.schem) · [Litematic](build.litematic) · [Structure](build.nbt) · [Layer data](layout.json) · [Materials](materials.json) · [8-tick captures](../../evidence/paired-2x3-8.zip) · [12-tick captures](../../evidence/paired-2x3-12.zip)

## Build and use

Read the diagram from the bottom up. Each line is one row, six blocks wide and one deep. Keep the front and back free beside the slime and honey.

```text
 . L w w w .    Lever on top of the leftmost lintel block
 w # # # # w    Dust on both outer shoulders
 # s . . s #    Top panels
 > S . . H <    Sticky pistons face the opening
 # s . . s #    Bottom panels
 # # # # # #    Permanent floor
```

Use 14 stone blocks (#), four smooth stone blocks (s), one slime block (S), one honey block (H), two sticky pistons, five redstone dust (w) and one lever (L). A dot means air. Place from the floor upward. The dust steps down at both ends of the lintel. Flip the lever on to close. Each piston moves one adhesive and its two smooth-stone neighbors. Slime and honey separate when the pistons retract. The door is exposed, with visible adhesive panels. Surrounding blocks can interfere with motion.

## How it was generated

The generator enumerated 121 pairs of columns and found [15 abstract cycles](mechanisms.json). An abstract move advances or retracts one group. This deliberately limited filter excludes some layouts that synchronized pistons might operate. Its serial path is a reachability witness. Minecraft can fire both sides on the same tick.

The generator then varied the roof path and lever. Among [128 routed candidates](screen.json), eight passed a two-cycle placement screen at the default position. The [earlier screen](before-bounds.json) accepted 16. Eight of those temporarily moved a floor block outside the box and now fail. The winner and its protocols were unchanged. Rank used occupied blocks, motors, total last-write latency and closing latency, then deterministic layout and route ties. The first ranked candidate passed both full simulator matrices. [Provenance](provenance.json) preserves that simulation-stage status, serial witness and the actual event order at the first location. This bounded family draws on the earlier opposed-piston controls. Neither novelty nor minimality has been established.

## Reproduce

```sh
./redlab synthesize examples/paired-2x3.json .runs/pair
d=.runs/pair/best
for i in 8 12; do
  ./redlab verify "$d/build.schem" "$d/interval-$i.json" ".runs/test-$i" --matrix
done
python3 scripts/paired_evidence.py
```

The last command independently replays the checked-in archives, validates hashes, checks event sequence equality, computes stable endpoint timing for all six cells on every tick, and compares the complete observed resting state with the initial placed state after each cycle. See the [timing histogram](timing.json). Each cadence covers 12 cycles at eight transforms and two positions. This includes a chunk edge. The combined totals per backend are **36,672 checks and 931,840 ordered events**. Tests start with the stone floor already present. Headless item placement does not prove a survival player can reach every click. Timings do not establish a public leaderboard result.

## Save and reload

The [restart archive](../../evidence/paired-2x3-reload.zip) includes this door and a separate extender control. At (15,100,−1) in the original orientation, the server restored all 30 non-air cells in the closed state and all 28 in the open state after two clean restarts. The door alone completed 24 cycles with 2,250 matching checks and 57,818 ordered events per backend. The first 12 used eight ticks between clicks and the last 12 used twelve. Initial construction placed 22 components on the floor. No placement was allowed after the first save. This covers settled states only.

```sh
python3 scripts/reload.py .runs/paired-replay --paired --replay evidence/paired-2x3-reload.zip
python3 scripts/reload.py .runs/paired-live --paired
```
