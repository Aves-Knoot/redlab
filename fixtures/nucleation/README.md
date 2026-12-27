# Piston changeover switch

This unmodified [Sponge schematic](https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/benchmarks/schematics/mechanical/piston_switch.schem) comes from Schem-at's [MIT-licensed benchmark corpus](https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/benchmarks/schematics/README.md). The upstream license is included here. Credit this as an imported benchmark in any derived run.

SHA-256 `09894d5c27bd775d4474dadbee0c8553e2147b52dac40ccba00e5ad2ed4d99fe`.

The chest contains port declarations and expectations. In file coordinates, the floor lever at (2,1,1) powers the east-facing sticky piston at (3,1,1). The piston moves a redstone block between (4,1,1) and (5,1,1). Treat positive dust power as true. Toggle the lever every ten game ticks for four cycles and inspect the following outputs at the end of each interval.

| Lever | Wire A (4,1,0) | Wire B (5,1,2) |
|---|---|---|
| On | Off | On |
| Off | On | Off |

The [upstream generator](https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/crates/nucleation/examples/gen_benchmark_schematics/mechanical.rs#L345-L395) also expects both wires off at tick 2 and B on at tick 3 during extension. The [26.3 capture](../../evidence/imported-switch.zip) confirmed these samples on all four cycles.

The Sponge v3 file has size 6 × 2 × 3 and DataVersion 4189. Its stored offset is (−2,0,0). Loaders that honor this offset shift all the coordinates above two blocks west unless you also place the schematic two blocks east. The raw file contains 13 occupied blocks including the metadata chest, in a volume of 36.
