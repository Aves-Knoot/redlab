# A 22-block 2×3 door with no permanent floor

The [campaign](../../../docs/CAMPAIGNS.md) promoted this generated door to Minecraft Java 26.3 after 128 candidate screens. The two sticky pistons move a slime column and a honey column. Removing the permanent floor from the [28-block comparison](../README.md) reduces the operating box to **6×5×1**. The different floor requirement matters for any comparison. The design is a rediscovery of the same mechanism.

[Schematic](build.schem) · [Litematic](build.litematic) · [Structure](build.nbt) · [Layers](layout.json) · [Material list](materials.json) · [Lineage](provenance.json)

## Build in free air

Place a temporary line of six stone blocks. Build up from the bottom row in the diagram. Remove all six supports before clicking the lever. Leave clear space in front of and behind the moving panels.

```text
 . L w w w .     Lever and three dust
 w # # # # w     Two dust on the shoulders
 # s . . s #     Upper panels
 > S . . H <     Sticky pistons facing slime and honey
 # s . . s #     Lower panels
```

Use eight stone (#), four smooth stone (s), five dust (w), two sticky pistons, one lever (L), one slime (S) and one honey (H). Dots indicate air. The lever closes the door when powered.

## Evidence

Sixteen cases at [8 game ticks](../../../evidence/air-2x3-8.zip) and sixteen at [12 game ticks](../../../evidence/air-2x3-12.zip) covered two positions and eight transforms. Each case placed 22 components, cleared the temporary supports, then exercised 12 cycles. All **384 cycles** closed on tick 3 and cleared on tick 1 including the click tick. The [independent replay](timing.json) checks every aperture cell on every tick and complete reset. Both backends matched on 34,368 assertions and 934,336 ordered events each.

A [separate persistence test](../../../evidence/air-2x3-reload.zip) restored 24 non-air cells while powered, then 22 while unpowered. The door passed 24 further cycles at one orientation on a chunk edge, with 2,106 checks and 57,896 ordered events per backend. The test did not save mid-motion. Neither test verifies player reachability, surrounding walls, full seamlessness or any record.

```sh
python3 scripts/paired_evidence.py --air
python3 scripts/reload.py .runs/replay-air --candidate discoveries/paired-2x3/air --replay evidence/air-2x3-reload.zip
```
