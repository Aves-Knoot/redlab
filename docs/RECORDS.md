# Java benchmark register

**No matching current 3×3 threshold has been confirmed.** Use 56 as a historical research target only. The [register](../records/benchmarks.json) preserves creator credit, evidence dates and uncertainties. The [2×2 timing control](DOOR_COMPARISON.md) has a separate Minecraft replay. The other rows record source claims only. All dimensions and times below come from the linked listings unless explicitly marked as a project control.

## Evidence reviewed on 2026-12-27 UTC

| Scope | Reported volume | Interpretation |
|---|---:|---|
| Historical 3×3 | 56 | [SacredRedstone](https://www.youtube.com/watch?v=rH34dMlb1Q8) gives 7×8×1 and May 22, 2017. [Minecraft Wiki](https://minecraft.wiki/w/Tutorial%3APiston_uses) describes a seamless, entityless design. [Squid 1701](https://redstonesquid.com/builds/1701) lacks those tags and describes a button build. Do not transfer its version claims. |
| [Java 26.3 Full Seamless 3×3](https://redstonesquid.com/records/java/43112-smallest-full-seamless-3x3-door-not-locational-not-directional?version=7) | 55 | [Build 9241](https://redstonesquid.com/builds/9241) uses 22 entities. A [55-volume tutorial](https://www.youtube.com/watch?v=dxcZcYBB75s) describes cart behavior that changed across versions. Check the exact variant. |
| [Java 26.3 No Entities Full Seamless 3×3](https://redstonesquid.com/records/java/26143-smallest-no-entities-full-seamless-3x3-door?version=7) | 495 | The heading identifies a flush build. Its history lists 550. Neither resolves the untagged 56 example. |
| [Java 26.3 Full Seamless 2×2](https://redstonesquid.com/records/java/24678-smallest-full-seamless-2x2-door-not-locational-not-directional?version=7) | 18 | [Build 5310](https://redstonesquid.com/builds/5310) discloses altered entities. Reject for normal construction. |
| [Downward double](https://redstonesquid.com/records/java/2126629-smallest-downward-2-piston-extender-not-locational-not-directional?version=7) and [downward triple](https://redstonesquid.com/records/java/2126824-smallest-downward-3-piston-extender-not-locational-not-directional?version=7) | 6 and 16 | Both listed as observerless. The volume convention for payload, extension space and stimulus needs confirmation before comparison. |
| [Nucleation 2×2](DOOR_COMPARISON.md) | 40 | Schem-at publishes a lever input, four output cells, exact settle times and held-state behavior. Count all operating parts and exclude the isolated test chest. The project's smaller version uses volume 30. |
| [Wiki 2×2](https://minecraft.wiki/w/Tutorial%3APiston_uses) | 24 | A six-column, four-row diagram labels this example seamless. Only geometry and stated tier were available from indexed text. The input, floor, release and precise enclosure are unresolved. |
| [T flip-flop control](https://minecraft.wiki/w/T_flip-flop) | 4 | The project counts one bulb, one comparator and its support inside a 2×2×1 box. Test the [bulb's edge response](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-21) with a separate input and output probe. This control has no record standing. |

The site calls the engine version 26.3.0. The JSON uses Mojang's 26.3 identifier. The [26.4.1 Full Seamless](https://redstonesquid.com/records/java/43112-smallest-full-seamless-3x3-door-not-locational-not-directional?version=351) and [26.4.1 No Entities](https://redstonesquid.com/records/java/26143-smallest-no-entities-full-seamless-3x3-door?version=351) pages display the same 55 and 495 values. No Java 26.4.1 simulation is implied.

## Comparison rules

1. Match Java release, doorway dimensions, pattern, objective, timing convention and restrictions. [Squid's record criteria](https://redstonesquid.com/records/java) separate size, speed and their respective tie breaks. For a strict size improvement require lower bounding volume after qualification. Record count and ticks separately.
2. [Full Seamless](https://redstonesquid.com/restrictions/full-seamless) requires a hallway without exposed circuitry. Its page leaves the exact tier definition to separate [door rules](https://docs.google.com/document/d/1kDNXIvQ8uAMU5qRFXIk6nLxbVliIjcMu1MjHjLJrRH4/edit), now reviewed in the [3×3 category update](THREE_RECORDS.md). Check both sides in both settled states and retain all intermediate frames. Verify the nine occupied closed positions, unobstructed open space and stable reset. A clear opening alone cannot certify the frame.
3. [No Entities](https://redstonesquid.com/restrictions/no-entities) allows item and falling-block entities as well as block entities. Apply the project's stricter ban on auxiliary operating entities. Ordinary internal piston block entities remain part of the vanilla mechanic. An unknown entity dependency fails qualification.
4. Count all machinery, supports, wiring and required clearances in the enclosing box across the cycle. Document input fixtures and swept space. Require reproducible construction, ordinary input, repeated cycles, rotations, coordinates, reloads and authoritative traces. Recheck current evidence and request independent community review through the user before any record claim.

## Offline workflow

Use Python 3.12 or later from the repository root. No extra packages or network access are required.

```sh
python3 records/catalog.py check
python3 records/catalog.py list --category door-3x3 --release 26.3
python3 -B -m unittest discover -s records -v
```

For manual import, duplicate a row into a new JSON array, choose a unique lowercase ID, update its sources and dates, and replace every inapplicable measurement with `null`. A missing creator list is represented by `[]`. Keep source-specific categories separate. Use a new ID for a new snapshot.

```sh
python3 records/catalog.py import additions.json merged.json
python3 records/catalog.py --db merged.json check
```

Import rejects duplicated keys or IDs and refuses to overwrite an existing file. Review the merged file before adopting it. The list command emits one JSON object per line, including conflicts. A release filter requires exact equality and excludes historical, all-time and control rows. No command grants record status or fetches an asset. Use the site's public links manually and respect [access restrictions](https://redstonesquid.com/robots.txt).

- `scope` is `historical`, `release`, `all_time` or `control`. A release row records only that version's listing. `established` refers to the relevant scope and differs from the UTC review date.
- `verification` is `documented` or `conflict`. Both describe source evidence only. A conflict can indicate incompatible rules, disputed version behavior or inconsistent sources.
- `dimensions` uses source order. Do not infer axis equivalence. The product must equal `volume`, including empty cells. A known `block_count` measures occupied cells. Times are integer game ticks. Read each row’s timing convention before any comparison. For the Nucleation control, the objective describes the last change of a four-cell output during closure. The objective names one of these four numeric fields.
- `restrictions` describes the category. The tri-state fields describe the actual build. A null value means unknown. Keep source caveats and any extra build limitations in `notes`.

## Validation backend assessment

Prefer Mojang's [headless GameTest entry point](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-21-5) for repeatable verification. Use fresh worlds, record ordered transitions and separate observation from setup. The [vanilla tick command](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-20-3) can help isolate a failing tick on a dedicated server. Frozen players and their mounts are exceptions to the normal freeze semantics. A fixed-tick snapshot cannot recover intra-tick ordering.

[Fabric Carpet v26.4.1](https://github.com/gnembon/fabric-carpet/tree/8ecb95a32fc99dab105f1da42a4f0f22af5c1e3f) is a server mod with an [MIT license](https://github.com/gnembon/fabric-carpet/blob/8ecb95a32fc99dab105f1da42a4f0f22af5c1e3f/LICENSE). This December 19, 2026 tag targets Minecraft 26.4, Fabric Loader 0.20.1 and Java 25. Scarpet offers [block-state inspection](https://github.com/gnembon/fabric-carpet/blob/8ecb95a32fc99dab105f1da42a4f0f22af5c1e3f/docs/scarpet/api/BlocksAndWorldAccess.md) and [tick events](https://github.com/gnembon/fabric-carpet/blob/8ecb95a32fc99dab105f1da42a4f0f22af5c1e3f/docs/scarpet/api/Events.md). Mechanics run in Minecraft, with [settings](https://github.com/gnembon/fabric-carpet/blob/8ecb95a32fc99dab105f1da42a4f0f22af5c1e3f/src/main/java/carpet/CarpetSettings.java) that can change dust updates, quasi-connectivity, piston push limits and block-entity movement. Treat it as an optional diagnostic tool. Keep the unmodified server as the final reference for sticky piston, observer, zero-tick and orientation tests. No schematic converter or dedicated differential suite was established in this review.

A local single-worker Gradle 9.9.4 build reached Loom 1.20.2 configuration. It was interrupted to avoid competing with primary builds on the four-core Mac. No Carpet binary, gameplay test or performance figure resulted. No Carpet code is distributed here.
