# Single piston extender

This is a generated rediscovery of a basic mechanism, with no originality or record claim. Tested in Java Edition 26.3. The 4×2×1 operating box includes six placed blocks, the input, the supports and space for a moving payload. No external wiring is used.

Build a row of three stone supports. On top, from west to east, place a floor lever facing north, a sticky piston facing east and one smooth stone. Leave the next position east empty. Toggle the lever every eight game ticks. When on, the stone moves east one block. When off, the stone returns. Test both settled ticks 7 and 8 on each step.

The source campaign uses examples/extender.json. From the repository root run the following with a fresh output directory.

```sh
./redlab search examples/extender.json .runs/generated
./redlab verify .runs/generated/best.schem .runs/generated/best.json .runs/extender-proof --matrix
```

This test covers item placement on stone, 12 cycles, eight transforms at two locations and ordered traces. It does not cover reloads, survival reachability or alternate input intervals.
