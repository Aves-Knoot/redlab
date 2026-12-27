# Two-sided 2×2 floor hatch

**The Deck design closes four smooth stone panels and covers the strips immediately to their left and right.** Its two sticky pistons, supports, wiring, lever and payloads fit a 6×2×3 operating box. The 28 occupied cells include 14 blocks per layer. The remaining eight cells count toward volume. Opening restores a clear vertical shaft and the complete mechanism. The [Minecraft captures](#minecraft-java-263-validation) cover all three profiles. Physical reach and restart tests remain open.

## Three different contracts

The [generator](../src/trapdoors.rs) tested 192 distinct layouts per profile. The X axis runs between the two actuators. Y is vertical. The target spans X = 2–3 and Z = 1–2, with a smooth stone closing surface at Y = 1. The shaft must be empty through the entire measured height when open. All coordinates exclude temporary construction scaffolding.

| Profile | What the extra cells do | X×Y×Z | Volume | Occupied | Screen passes | Final matrix checks |
|---|---|---:|---:|---:|---:|---:|
| Compact | Moves only the panels. Vacant strips beside the closed surface remain exposed. | 6×2×3 | 36 | 22 | 48/192 | 43,968 |
| Deck | Fills the neighboring strips with moving caps and adhesive blocks. | 6×2×3 | 36 | 28 | 12/192 | 47,040 |
| Ring | Adds a fixed 4×4 smooth stone rim surrounding the 2×2 opening. The closed panel is recessed one block below the rim. | 6×3×4 | 72 | 34 | 48/192 | 91,392 |

Each selected layout passed all 32 simulator trials and all listed checks. No screen was unsupported. For every winner the last write in the shaft occurred on game tick 3 during closure and game tick 1 during opening. This counts the lever action as tick 1. A write that removes a block from the shaft can precede the piston finishing its motion outside the shaft. The test also checks the entire resting box at the last two ticks of every open phase.

**Boundaries matter.** The two compact layouts have exposed wiring along one edge. Deck's outermost cells at X = 0 and 5 lose their caps when the inner strips fill. The upper support strips include slime and honey. A player could encounter gaps farther out. Neither 36-volume option includes a surrounding installation floor. Ring covers those inner strips with permanent stone and adds the front and back edges. All three depend on free space around the moving adhesives, including below. Adding an ordinary floor or walls there can change push loads.

The [target review](NEXT_TARGETS.md#what-the-community-listings-establish) lists a [No Entities reference](https://redstonesquid.com/builds/5981) with different component and frame restrictions. The [catalogue distinguishes wiring placement tiers](https://redstonesquid.com/restrictions/trapdoor). These generated layouts use slime and honey and have no independently established community classification. No ranking against public volume figures follows.

## How the search works

Each half carries its two stone caps on adhesive blocks directly underneath. Two opposing horizontal sticky pistons drive those loads inward by one block each. A single lever on a six-position dust route controls both ends. The generator selects the adhesive independently on each side, the input location, and stone or immovable obsidian backing along the power route. Compact and Ring move each driver independently between the two panel rows, extending the wiring at that end when needed. Deck fixes both motors next to the power route and varies how the side covers attach.

In Deck, a third adhesive block trails each two-block carrier. An upper adhesive on that runner pulls a smooth stone cap sideways over the piston head. The upper adhesive also fills the neighboring strip in its own row. Omitting either bridge leaves the cap behind even when the central four blocks close.

The sweep uses player item actions, removes temporary supports and checks construction at tick 96. Two cycles follow with eight game ticks between lever uses. Each powered endpoint checks the lever, all four panel blocks and their adhesive carriers, the extended bases and heads, strip occupancy and any fixed rim. For each endpoint it checks both the last and penultimate ticks. The unpowered endpoint checks all cells, including air. Nonair writes outside the allowed box fail the test even between samples.

Among Deck's 192 trials, 96 with movable backing exceeded the box at tick 97. Of the remainder, 72 missed the strip requirement at tick 103, and 12 with matching adhesive on both sides failed reset at tick 111. The other 12 succeeded. The tests in the source exercise these three failure modes.

Within each profile the search ranks by occupied count, sum of shaft latencies, timing pair and layout key. It freezes the placed wire connections and reruns candidates in rank order until one passes 12 cycles at each of two intervals, eight transforms and two origins. Each selected build had opposite adhesives and obsidian along the inner four supports. The first-ranked layout passed in all three profiles. This bounded sweep does not establish optimality beyond the enumerated choices.

## Reproduction

Run from the repository root, choosing a new directory.

```sh
cargo run --release --locked -j 1 -- trapdoor-study .runs/trapdoors
for profile in deck compact ring
do
  for interval in 8 12
  do
    path=".runs/trapdoors/$profile"
    cargo run --release --locked -j 1 -- validate "$path/layout.json" "$path/interval-$interval.json" "$path/check-$interval" --matrix
  done
done
```

The reference run used TickWright targeting Java 26.3, one CPU worker on Intel macOS, and origins (0, 100, 0) and (15, 100, −1). The command writes a summary, each profile's complete screen, matrix rejections, trial scores, material list, layout and protocols. It also writes and round-trips Sponge, Litematic and structure files. The data records generated designs separately from any outside reference.

## Minecraft Java 26.3 validation

Each selected design passed placement, operation and complete reset over 32 matrix trials, two origins, eight transformations, two lever intervals and 384 cycles. The paired event streams matched in order in all 96 trials. This tests only the stated profiles and free surroundings.

| Build and exports | 8-tick capture | 12-tick capture | Combined checks per engine | Matching ordered events |
|---|---|---|---:|---:|
| [Compact](../discoveries/trapdoors/compact/) | [ZIP](../evidence/hatch-compact-8.zip) | [ZIP](../evidence/hatch-compact-12.zip) | 43,968 | 1,103,840 |
| [Deck](../discoveries/trapdoors/deck/) | [ZIP](../evidence/hatch-deck-8.zip) | [ZIP](../evidence/hatch-deck-12.zip) | 47,040 | 1,258,400 |
| [Ring](../discoveries/trapdoors/ring/) | [ZIP](../evidence/hatch-ring-8.zip) | [ZIP](../evidence/hatch-ring-12.zip) | 91,392 | 1,112,992 |

The compact matrices ran concurrently in isolated worlds using [parallel verification](PERFORMANCE.md). The combined elapsed time was 106.48 seconds during other heavy local work. No controlled serial baseline was recorded for those matrices.
