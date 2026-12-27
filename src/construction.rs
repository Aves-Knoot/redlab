//! Rebuild simple components using player item placement on the supplied foundation.
use anyhow::{Context, Result, bail, ensure};
use tickwright_schematic::Schematic;
use tickwright_trace::{Action, Stimulus, fixture::PlaceInput};

pub fn place(s: &Schematic, warmup: u32) -> Result<(Schematic, Vec<Stimulus>)> {
    let mut base = s.clone();
    let mut clicks = vec![];
    // Schedule lintel blocks outward from known supports. Unsupported floating
    // components still fail before simulation.
    let mut placed = std::collections::BTreeSet::new();
    let mut order: Vec<_> = s.blocks.iter().collect();
    order.sort_by_key(|([x, y, z], _)| (*y, *z, *y > 0 && s.block([*x, *y - 1, *z]).is_air(), *x));
    for ([x, y, z], block) in order {
        if *y == 0 {
            ensure!(
                matches!(
                    block.id.as_str(),
                    "minecraft:stone" | "minecraft:smooth_stone" | "minecraft:chest"
                ),
                "construction mode requires inert stone foundation, optional metadata chest"
            );
            placed.insert([*x, *y, *z]);
            continue;
        }
        let item = block
            .id
            .strip_prefix("minecraft:")
            .context("unsupported namespace")?;
        let look = match item {
            "sticky_piston" | "piston" | "repeater" => match block.get("facing") {
                Some("east") => "west",
                Some("west") => "east",
                Some("north") => "south",
                Some("south") => "north",
                _ => bail!("requires horizontal facing"),
            },
            "lever" => {
                ensure!(block.get("face") == Some("floor"), "requires a floor lever");
                block.get("facing").context("missing lever direction")?
            }
            "stone" | "smooth_stone" | "redstone_wire" | "redstone_block" | "waxed_copper_bulb"
            | "redstone_lamp" => "north",
            _ => bail!("unsupported construction item {item}"),
        };
        let down = [*x, y - 1, *z];
        let (pos, face) = if placed.contains(&down) {
            (down, "up")
        } else if matches!(item, "stone" | "smooth_stone") && placed.contains(&[x - 1, *y, *z]) {
            ([x - 1, *y, *z], "east")
        } else if matches!(item, "stone" | "smooth_stone") && placed.contains(&[x + 1, *y, *z]) {
            ([x + 1, *y, *z], "west")
        } else {
            bail!("requires an already placed support for {:?}", [*x, *y, *z])
        };
        placed.insert([*x, *y, *z]);
        let item = if item == "redstone_wire" {
            "redstone"
        } else {
            item
        };
        clicks.push(Stimulus {
            tick: clicks.len() as u32 + 1,
            action: Action::Place,
            pos,
            state: None,
            quiet: false,
            discard_contents: false,
            page: None,
            time: None,
            summon: None,
            place: Some(PlaceInput {
                item: item.into(),
                face: face.into(),
                look: look.into(),
                pitch: 0,
                hit: None,
                sneak: true,
            }),
        });
    }
    ensure!(
        !clicks.is_empty() && clicks.len() as u32 <= warmup,
        "allow at least one warmup tick for every placement"
    );
    base.blocks
        .retain(|(p, b)| p[1] == 0 || b.id == "minecraft:chest");
    Ok((base, clicks))
}
