# Imported 3×3 controls

These two designs are [Redstonepedia](https://github.com/vjeux/redstonepedia/tree/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a) controls. Count them and their derivatives separately from independent discoveries. Neither import establishes a community record or reproduces a timing by itself.

## Measurements and provenance

| Archive ID | Upstream swept box, excluding lever | Upstream open / close | Initial box with lever | Initial non-air cells | Placed, excluding heads |
|---|---|---|---|---:|---:|
| [e78k-h5-41b](../records/redstonepedia/56/source.txt) | 7 × 8 × 1 = 56 | 36 / 19 gt | 7 × 9 × 1 = 63 | 44 | 41 |
| [satwire-63b-49-49b](../records/redstonepedia/63/source.txt) | 7 × 9 × 1 = 63 | 15 / 15 gt | 8 × 9 × 1 = 72 | 52 | 49 |

The first two numeric columns report [upstream results](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/LEADERBOARD.md). The last three count the local closed layouts. Each carries three initially extended sticky pistons and three matching heads. Excluding the input from the static bounding box reproduces the reported dimensions. A local **swept** measurement must also inspect the complete operation. The project counts the lever and all operating dependencies.

- [Agent e78k](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/LEADERBOARD.md#L21) modified the lower right of e78k-h4-42b. The 56 label here refers specifically to this agent's build. It is separate from [SacredRedstone's historical design](RECORDS.md).
- The [satwire track](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/tracks/satwire/NOTES.md#L144-L150) erased and synthesized wiring for the pockets-63b-50 mechanism. The [c79 notes](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/tracks/c79/NOTES.md) trace that piston arrangement to a community door reconstructed from screenshots supplied by vjeux. Those notes do not establish the original community designer's name.
- The [MIT notice](../records/redstonepedia/LICENSE), © 2026 Christopher Chedeau, covers both source files. The [manifest](../records/redstonepedia/manifest.json) records the exact upstream paths, revision, Git blob IDs and SHA-256 digests. Only the named text files and license are bundled from upstream. Export tools may populate a generic author field. Keep this manifest with every derivative.

## Layouts and ports

| Control | Tickwright | Port map | Sponge | Litematica | Structure |
|---|---|---|---|---|---|
| e78k | [Layout](../records/redstonepedia/56/layout.json) | [Ports](../records/redstonepedia/56/ports.json) | [Schem](../records/redstonepedia/56/build.schem) | [Litematic](../records/redstonepedia/56/build.litematic) | [NBT](../records/redstonepedia/56/build.nbt) |
| satwire | [Layout](../records/redstonepedia/63/layout.json) | [Ports](../records/redstonepedia/63/ports.json) | [Schem](../records/redstonepedia/63/build.schem) | [Litematic](../records/redstonepedia/63/build.litematic) | [NBT](../records/redstonepedia/63/build.nbt) |

Follow the [source format](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/docs/tools.md#design-files). The original layer origin is (−2,0,0), with layers −3 through 5. Normalize to file indices by adding (2,3,0) to each source coordinate. For a test displacement **d**, place local (0,0,0) at **d** + (−2,−3,0). This places the aperture's lower corner at **d**. The [32 offsets](../records/redstonepedia/offsets.json) follow the [judge's default order and 28 extras](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/crates/piston-door/src/lib.rs#L309-L379). The extra offsets were checked against the pinned Rust function.

Both apertures occupy x=2…4, y=3…5, z=0 locally. Both start closed with **powered** levers. Click once to open and again to close. The e78k lever stands at (3,8,0) above the central piston. Its panels are stone. Satwire uses a wall lever at (7,8,0) and vertical oak logs. Preserve the initial wire connections, repeater states, powered components, observers and piston heads. These layouts are snapshots with no stimuli. The JSON origin carries the coordinate translation. A schematics importer may choose a new world origin, so always supply the port map.

## Reproduction limits

1. [The source judge](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/crates/piston-door/src/lib.rs#L1093-L1145) pastes raw states, updates wire shapes, sends self-updates in coordinate order and waits for idle. Its default limit is 400 ticks. A quiet paste alone cannot reproduce that initialization or establish survival construction.
2. [Reported timing](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/docs/rules.md#L208-L215) uses the worst of three cycles at the first position. Opening time is the first tick from which the aperture and walkway remain collision-free with no moving blocks. Closing time is the first tick from which every panel keeps its original state. The judge permits bounce before these points. Run all 32 positions. Rotation tests form a separate check.
3. The [rules](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/docs/rules.md#L58-L66) describe full restoration. The [pinned implementation](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/crates/piston-door/src/lib.rs#L1164-L1299) allows the closed region to repeat any earlier closed state and allows up to eight additional cycles to find a period. Record deviations from exact initial reset separately.
4. [The seamless table](https://github.com/vjeux/redstonepedia/blob/f0f452eba450a2b64aa259b4f1cf39c0595ecc0a/designs/piston-door-3x3/LEADERBOARD.md#L209-L221) assigns FULL to both. Only satwire has a positive hallway designation. A clear opening alone proves neither tier nor hallway compatibility. Check the 12 matching frame cells when open. The closed files each have three matching frame cells, with the other nine panel blocks in the aperture.

## Rebuild and check

From the repository root on macOS or Linux, build the CLI first, then run the offline checks.

```sh
./redlab --help
python3 -B records/redstonepedia/convert.py
REDLAB_BIN="$PWD/target/release/redlab" python3 -B -m unittest discover -s records -v
```

The converter accepts only this flat-file subset, verifies the source hashes and regenerates both JSON files per design. The optional executable test reads the six bundled exports, generates six fresh copies in temporary storage and compares every block coordinate and exact property set. The import tests cover file fidelity. They leave in-game behavior to the independent simulation and server runs.

## Negative controls and independent trace checks

Run the same record tests above for the [seven deliberate faults](../records/redstonepedia/negatives/cases.json). The [test harness](../records/redstonepedia/test_audit.py) first checks the unmodified [26.3 capture](../records/redstonepedia/negatives/pilot56.json.gz) by hash and verdict. This is the actual three-cycle pilot for e78k at offset zero, byte-identical after decompression to the corresponding final capture. Each test changes a fresh copy in memory. The injected faults test the checker. They do not describe failures observed in Minecraft.

| Mutation | Required outcome |
|---|---|
| Add stone on the front or rear approach | `blocked_sightline` |
| Keep the lever's supporting piston in the world but omit it from the counted cells | `uncounted_support` |
| Delete the input notification at the support or one block beyond it | `skipped_support_update` |
| Report a collision at the end of opening despite an air aperture | `open_collision` |
| Pass at offset zero and obstruct the open aperture at every other location | One pass and 31 `open_aperture_blocked` failures. A partial run retains one failure with 30 untested |

To audit a fresh set of captures, point the [checker](../records/redstonepedia/audit.py) at the directory containing `ctrl56_00@r0.json` through `ctrl63_31@r0.json`.

```sh
python3 -B records/redstonepedia/audit.py path/to/run/vanilla
```

The command checks names and origins against the 32 offsets for each design. It exits with 0 for a complete pass, 1 for a detected fault, or 2 for incomplete coverage without an observed fault. A copied trace carrying the wrong offset identity counts as untested. A demonstrated failure still counts if other positions are missing.

All 64 unrotated captures passed these limited checks. The replay requires air along the nine axial lines three blocks in front and behind at initialization and after each half-cycle. It checks the nine panel states when closed, air and the server's collision probe when open, and notifications after all six lever changes. A neighbor event at the support and one directly beyond it provides evidence for both broadcasts without proving causality. These checks do not score the surrounding frame, visibility from oblique angles, moving phases, timing, exact reset, survival placement or full seamlessness.
