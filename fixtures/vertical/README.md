# Vertical placement and retraction tests

The constructor sets player pitch for vertical pistons and observers. For a vertical mechanism it fills unsupported gaps with temporary stone, builds upwards and removes the temporary blocks in reverse order before removing the working platform. Simulation and Java both check the final absence of supports. These are item actions in GameTest. Player approach, line of sight and inventory management are outside the test.

- The [placement fixture](layout.json) contains an upward piston, a downward sticky piston and observers facing both ways. All 16 [Java 26.3 trials](../../evidence/vertical-stack.zip) passed 49 checks each, with 19,264 matching ordered events per backend.
- The [short extender](short.json) reached the requested two-block extension, then failed the full reset at tick 146. Both backends agreed on 24 of 27 successful checks per case and all 8,400 events across 16 cases. The [negative archive](short-negative.zip) preserves the failures. The payload finished one cell below its initial position.

```sh
d=fixtures/vertical
./redlab verify "$d/layout.json" "$d/protocol.json" .runs/vertical --matrix
# Expected nonzero exit for the negative test
./redlab verify "$d/short.json" "$d/short-protocol.json" .runs/incomplete --matrix
```
