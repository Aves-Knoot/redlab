# Sources and redistribution

| Component | Revision | Integration and terms |
|---|---|---|
| [Tickwright](https://github.com/httptim/tickwright/tree/5ad71da4b5449da3605185c91049beb7459fe28a) | 5ad71da4b5449da3605185c91049beb7459fe28a | Rust engine, trace, materials and schematic libraries plus Java capture harness. MIT option, [notice](licenses/Tickwright-MIT.txt). |
| [Nucleation](https://github.com/Schem-at/Nucleation/tree/0454f251749661b679aa2c515d502dea580cdd4d) | 0454f251749661b679aa2c515d502dea580cdd4d | Schem-at piston switch and 2×2 door imported unchanged, [MIT notice](fixtures/nucleation/LICENSE) and [provenance](fixtures/nucleation/README.md). |
| [Minecraft Java server](https://www.minecraft.net/en-us/download/server) | 26.3 | Proprietary, subject to [Minecraft terms](https://www.minecraft.net/en-us/eula). Downloaded locally for GameTest only. Never commit, bundle or publish the jar or extracted libraries. |
| [Temurin](https://adoptium.net/) | 25.0.5.1+2 | Local test JDK, separate installation. |

The [official release metadata](https://piston-meta.mojang.com/v1/packages/8a56e718e635b6285e362744be29149f3402cc6c/26.3.json) specifies SHA-1 33680f5f2ac32864d6d7cf5e56a705fdb3e05f4c. The driver pins the corresponding SHA-256. The build resolves Rust crates from Cargo.lock. Their source packages retain their individual notices. No third-party application binaries are part of the Git tree.

The [solver experiment](docs/SOLVERS.md) has a separate lockfile and [notices](research/solvers/licenses/). The [Carpet assessment](docs/RECORDS.md) covers v26.4.1 (MIT) without integration. The [evaluation of secondary projects](docs/SEARCH.md) documents why their sources remain separate.

The door study and research controls adapt the opposed-piston topology of [Schem-at's Nucleation 2×2 benchmark](https://github.com/Schem-at/Nucleation/blob/0454f251749661b679aa2c515d502dea580cdd4d/crates/nucleation/examples/gen_benchmark_schematics/mechanical.rs). The [MIT notice](fixtures/nucleation/LICENSE) applies to that source. No upstream world downloads were bundled.

[Redstonepedia](https://github.com/vjeux/redstonepedia/tree/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a) provides the [classic6 2×2 control](docs/SOLID.md), two imported 3×3 source layouts and their converted forms under the [MIT license](records/redstonepedia/LICENSE). See [revision, authors and measurement rules](docs/REDSTONEPEDIA.md) and the [file manifest](records/redstonepedia/manifest.json).
