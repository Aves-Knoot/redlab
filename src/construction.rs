//! Rebuild simple components using player item placement on the supplied foundation.
use anyhow::{Context, Result, bail, ensure};
use tickwright_schematic::Schematic;
use tickwright_trace::{Action, Stimulus, fixture::PlaceInput};

pub fn place(s: &Schematic, warmup: u32) -> Result<(Schematic, Vec<Stimulus>)> {
    let mut base = s.clone();
    let mut clicks = vec![];
    for ([x, y, z], block) in &s.blocks {
        if *y == 0 {
            ensure!(
                matches!(
                    block.id.as_str(),
                    "minecraft:stone" | "minecraft:smooth_stone" | "minecraft:chest"
                ),
                "construction mode requires inert stone foundation, optional metadata chest"
            );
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
        let pos = [*x, y - 1, *z];
        ensure!(
            !s.block(pos).is_air(),
            "requires support under {:?}",
            [*x, *y, *z]
        );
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
                face: "up".into(),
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
