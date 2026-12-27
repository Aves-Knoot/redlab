# Storing the fourth panel overhead

The 6×9×1 mechanism clears all nine panels and restores the entire starting grid with three scripted levers. It takes **30 clicks to open and 16 to close**. The [Door Rules](https://docs.google.com/document/d/1kDNXIvQ8uAMU5qRFXIk6nLxbVliIjcMu1MjHjLJrRH4/) require one input device and a single use per transition. This is a timing experiment. It has no qualifying record volume.

## Why move a panel upstairs?

The [four-stone floor](FERRY.md) required a switch in front of the door. Moving the fourth panel to the ceiling frees that position. The right side can still send pulses down toward the floor, unlike the original [three-switch arrangement](COUPLED.md), where the observer at (5,2) faces down to read the note block. That earlier rig uses fewer clicks, 34 per cycle.

The drawing shows the three-switch experiment. Look along Z, with X increasing eastward. The nine closed cells are X=1–3 and Y=3–5. Lowercase d, u and w are sticky pistons. W is extended and * marks its head. The horizontal pistons > and < are ordinary pistons. F, A and K are switches. O is an observer, + dust, G glass, L a lamp, N a note block, t a torch and X obsidian. A hash denotes stone or a substituted panel. The two foundation stones stay stone.

```text
Y   closed    open
8   GdA++L    GdA++L
7   FddddO    FddddO
6   >....<    >###.<
5   ####.O    #...#O
4   ####.w    #...#w
3   ####.w    #...#w
2   X..*WO    X###wO
1   +uut#N    +uut#N
0   #OuOK.    #OuOK.
    012345    012345
```

The four-switch control has lever B in place of the dust at (3,8). Joining that wire lets A also operate the lamp. An observer under the lamp drives the westward shifter. Its motion triggers the observer at (5,5), which pulses the two right-hand sticky pistons. The observer at (5,2) sees the lower of these pistons.

In the three-switch run, F and A first move the extra panel from (1,4) to the row above. At game tick 61 the four upper panels occupy (1,5) through (4,5). A [bounded search](../research/passive/loft_search.py) from that intermediate state found a way to lift the left three while leaving the fourth in the right wall. It evaluated 5,342 transitions for this step and 15,798 for the return from the open upper assembly. The prefix and floor sequence are supplied. These searches omit the lower mechanism and use heuristic deduplication. Replay checks the combined schedule continuously from the original closed state.

## Java 26.3 results

| Script | Cycles | Center clears / returns, game ticks from phase start | Last write, open / close | Ordered events |
|---|---:|---:|---:|---:|
| [Four switches](../research/passive/loft.json) | 24 | 133 / 89 | 145 / 92 | 324,960 |
| [Three switches](../research/passive/loft3.json) | 24 | 132 / 73 | 144 / 76 | 536,280 |

Each script ran at two origins, with stone and quartz panels, with 18 or 39 ticks after the final click, for three cycles per case. Each test includes 72 additional hallway blocks in six rings flanking the mechanism, giving a **6×9×7 test box**. Every recorded block write stayed in the central layer. The Java collision probe checked the 3×3 passage over all seven layers. At each deadline it was clear when open and blocked when closed. The checks also require an idle mechanism, an empty opening with a twelve-block rim, exact reset and zero detected entities. All ordered events and piston power samples matched the simulator. The [verifier](../research/passive/verify.py) now uses the specified central depth for a 6×9 rig with a hallway.

The observer produced eleven rising edges during opening and seven during closure in the three-switch run. In simulator controls at the first stone site, replacing that observer with glass still passed both programs. Suppressing K instead left the center in place on the first opening in both. The available pulses do **not** yet operate the floor. The four-switch simulation also passed after deleting opening clicks at ticks 44, 45, 51 and 63. That 42-click schedule has no Java capture.

The experiments start with installed block states. Survival construction, input replacement, reloads, angled visibility, disturbance tolerance and independent verification remain open. The next wiring test is to derive the floor motion from the side pulses, then check the same physical input in both directions.

## Repeat the measurements

Use the release examples from the [setup instructions](../README.md). The [four-switch](../evidence/exchange-loft.zip) and [three-switch](../evidence/exchange-loft3.zip) archives contain the stimuli and Java traces.

```sh
set -e
out=$(mktemp -d)
python3 -B research/passive/loft_search.py
for mode in loft loft3
do
    python3 -B research/passive/verify.py "$out/$mode" --mode "$mode" --replay "evidence/exchange-$mode.zip"
    cmp "$out/$mode/report.json" "research/passive/$mode.json"
done
```
