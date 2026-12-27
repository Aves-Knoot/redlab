# An 18-block 2×2 door in free air

This [generated variant](build.schem) uses two sticky pistons, slime and honey in a 6×4×1 box. The earlier [opposed-piston design](../door-2x2/scaffold/README.md) uses four sticky pistons and 20 blocks in the same box. The bottom row must have empty space underneath for this test. A stone walkway there can move.

[Layout](layout.json) · [Materials](materials.json) · [Litematic](build.litematic) · [Structure](build.nbt) · [8-tick evidence](../../evidence/paired-2x2-8.zip) · [12-tick evidence](../../evidence/paired-2x2-12.zip)

```text
 . L w w w .     Lever and dust
 w # # # # w     Dust and stone
 # s . . s #     Smooth stone panels
 > S . . H <     Sticky pistons, slime and honey
```

Build upward from six temporary stone supports. Remove the supports before operating. Both bottom payloads need clear space in front and behind. Turn the lever on to close and off to open.

Of nine generated pairs, three passed the abstract path check. Of the first 128 routes with these pairs, 26 passed the initial placement screen. The selected door completed **384 cycles** in Java 26.3 with 25,664 checks and 871,232 ordered events per backend. Every closing took three game ticks and every opening took one, including the lever tick. See the [histogram](timing.json) and [simulation-stage lineage](provenance.json). The 16 configurations at each interval include both positions and all eight transforms. Reloads, alternate surroundings and survival construction remain unverified. This exposed door has no seamlessness or record claim.

```sh
./redlab synthesize examples/paired-2x2.json .runs/two
python3 scripts/paired_evidence.py --height 2
```

## Counterexample

Adding a continuous six-stone floor produces [this layout](../../fixtures/doors/outside/layout.json) and [protocol](../../fixtures/doors/outside/protocol.json). During the first closure a piston pushes part of the floor outside the declared operating box. The [negative Java 26.3 capture](../../fixtures/doors/outside/negative.zip) matches all 802 scheduled samples and every one of the 29,290 ordered events. Both backends report a moving piston at (−1,0,0) on tick 45. Requiring every non-air write to remain in the box rejects this case. The regression includes moving pistons and ignores neighbor notifications in empty space.

```sh
d=fixtures/doors/outside
./redlab validate "$d/layout.json" "$d/protocol.json" .runs/outside
```

Expect a nonzero exit with a block outside the operating box at tick 45. The unmodified build above has no permanent floor.
