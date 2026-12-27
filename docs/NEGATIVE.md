# Can the door checks reject the wrong design?

**One real sightline failure and three synthetic validation failures.** These tests distinguish a complete stone face from a clear rear approach, an accurate count from a complete list of supports, and a position-dependent failure from a direction-dependent one. The [report](../records/negative/results.json) keeps the unchanged Java observations separate from the in-memory mutations. The archived files stay unchanged.

## What the captures establish

| Check | Unchanged Java 26.3 evidence | Result |
|---|---|---|
| Rear sightline while closed | [Plain 3×3 at 20](../evidence/plain20.zip) and [28 ticks](../evidence/plain28.zip), unrotated at both origins | All 48 closures fail the two-sided approach rule. All 48 openings clear the entire passage. |
| Counted support and ordered updates | [Imported 56 and 63](../evidence/controls.zip), 32 positions each | All 64 traces pass, covering 384 clicks. |
| Location versus direction | [Direct three-piston door](../evidence/door-variants.zip), two origins and eight orientations | Four orientations fail at **both** origins. The other four pass at both. |

The plain door places stone in all nine target cells, yet honey and slime obscure six of them from the back. In [layout coordinates](../discoveries/plain-3x3/layout.json) the backing spans x = 2…4 and y = 3…4 at z = 2. The temporary foundation raises those y values by one in the traces. At tick 460 in the 20-tick run, the front three cells of depth along each ray are clear. The backing interrupts the corresponding rear rays. The checker repeats this measurement through all 12 closures per run. This is a failure of the stricter visibility rule. The original [plain-panel task](PLAIN_AUDIT.md) permits the backing.

The [three-piston control](../fixtures/doors/README.md) retains stone in the passage at tick 20 in r0, r90, mr180 and mr270. A comparison that changed both position and orientation could misattribute this to a position. A location claim requires grouping by the same layout, orientation, timing and test procedure.

## Deliberate faults

The [earlier audit](REDSTONEPEDIA.md#negative-controls-and-independent-trace-checks) already tests missing support events, axial obstruction, a collision and a simulated positional failure. These additions change one condition at a time on the real **63-volume wall-lever** captures.

- **Hide a support without changing the count.** Remove the lever support at (6, 8, 0) from the reported inventory and substitute the empty cell (0, 8, 0). Both lists still contain 52 positions. The coordinate check returns `uncounted_support`.
- **Drop only the first support notification.** The source trace delivers repeated notifications to the block behind the wall lever. Removing the first leaves later events that satisfy a membership check. The more specific check returns `first_support_notification_missing`. On these two unrotated controls the first twelve input-phase neighbor events cover the six direct neighbors twice in order. Other designs can interleave updates, so this sequence is a regression expectation for these layouts alone. A missing event in a synthetic trace does not prove a missing game update.
- **Work at one offset only.** Recover each of the 32 original traces, validating its location and original SHA-256. Leave the first one unchanged. At each other offset add one obstructing stone at (3, 4, 0) just before the first open endpoint is measured. The audit reports one pass and 31 `open_aperture_blocked` failures. One pass plus 31 unobserved positions is instead `untested`. One pass, 30 failures and one unobserved position still rejects the door, leaving the exact one-success claim unresolved. A repeated position cannot fill a gap.

## Simulator follow-up

The [position sweep](../records/negative/positions.json) found no location failure in 1,152 simulator trials. It selected all 288 successful imported-control rows from the [saved campaign table](CAMPAIGNS.md#recount-and-provenance), including the parents. This gives 44 from the 56 family and 244 from the 63 family. Each passed at the first four [aperture offsets](../records/redstonepedia/offsets.json), (0, 0, 0), (−7, 3, 5), (5, −11, −6) and (−3, 40, 2). Credit and the upstream license remain with the [original imports](REDSTONEPEDIA.md).

The [sweep](../records/negative/offsets.py) uses an unrotated paste with one settling tick, followed by two opening and closing cycles at 48 game ticks per input. It checks initial states, every observed non-air write against the box, all nine aperture cells, twelve open frame cells and full block-state reset. It does not check pending scheduled ticks or independently establish survival placement. The other 28 positions and new Java captures of the edited designs are outside this screen. The absence of a failure here cannot establish position independence. No unchanged capture inspected here demonstrated an uncounted support or a skipped initial notification.

## Reproduce without a server

From the project root, the first two checks use Python and the committed evidence only. The last command uses the prebuilt TickWright trace executable. It runs one process at a time in batches of eight layouts.

```sh
python3 -B -m unittest discover -s records/negative -t records -v
python3 -B records/negative/check.py | diff - records/negative/results.json
python3 -B records/negative/offsets.py | diff - records/negative/positions.json
```
