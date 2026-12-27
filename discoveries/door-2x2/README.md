# Compact 2×2 piston door

This [working build](build.schem) adapts the [Schem-at Nucleation piston_door2x2 generator](https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/crates/nucleation/examples/gen_benchmark_schematics/mechanical.rs) under the [MIT license](../../fixtures/nucleation/LICENSE). The reduction is relative to our padded reconstruction of its moving mechanism. No metadata chest is counted on either side. This is an exposed redstone door. It has no seamless or record designation.

| Java 26.3 | Operating box | Volume | Occupied blocks |
|---|---|---:|---:|
| [Adapted baseline](baseline.schem) | 8 × 5 × 1 | 40 | 31 |
| [Smaller variant](build.litematic) | 6 × 5 × 1 | 30 | 24 |

## Construction

Look at the door with east to your right. The rows below run from roof to foundation. A dot is empty space.

```text
Lwwwww
######
>s..s<
>s..s<
##..##
```

Place four stone footings, leaving the two middle cells open. Stack two inward-facing sticky pistons at each outside end. Put two smooth stone blocks against the face of each stack. Bridge the entire top with six stone blocks. Add a floor lever on the western end facing north and lay five redstone dust along the rest of that row. The upper row powers the pistons and the lower pair relies on quasi-connectivity.

Start with the lever off and flip it to close, then flip again to open. The verification alternates every 10 game ticks for 12 cycles. The foundation is prelaid and the remaining 20 blocks are placed using item clicks. The two empty floor cells are intentional. Adding a walkway, lining or wall is outside the tested box. The test checks the aperture, piston bases and moving blocks at elapsed ticks 8, 9 and 10. It does not certify minimum latency, player clearance during transitions, reload behavior or every possible input cadence.

## Reproduce

From the project root use a new directory for each experiment.

```sh
./redlab door-study .runs/study
./redlab verify .runs/study/optimized/build.schem .runs/study/optimized/protocol.json .runs/final --matrix
```

The [full enumeration](trials.json) evaluates a bounded family of 192 layouts with three cycles each. The [strategy replay](comparison.json) starts from the same functional seed and allows 12 further queries per method. It models sample efficiency, excluding optimizer runtime. The connected-first strategy was developed on these examples. It needs testing on held-out families.
