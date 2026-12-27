//! Rebuild simple components using player item placement on the supplied foundation.
use anyhow::{Context, Result, bail, ensure};
use tickwright_schematic::Schematic;
use tickwright_trace::{Action, BlockState, Stimulus, fixture::PlaceInput};

pub fn place(s: &Schematic, warmup: u32) -> Result<(Schematic, Vec<Stimulus>)> {
    place_with_stacks(s, warmup, false)
}

fn place_with_stacks(
    s: &Schematic,
    warmup: u32,
    scaffold: bool,
) -> Result<(Schematic, Vec<Stimulus>)> {
    let mut base = s.clone();
    let mut clicks = vec![];
    // Raised hatch panels and vertical mechanisms need temporary pillars.
    // Preserve the original one-layer horizontal campaign placement policy.
    let allow_stacks = (scaffold && s.size[2] > 1)
        || s.blocks.iter().any(|(_, b)| {
            matches!(b.get("facing"), Some("up" | "down"))
                && matches!(
                    b.id.as_str(),
                    "minecraft:piston" | "minecraft:sticky_piston" | "minecraft:observer"
                )
        });
    let mut temporary = vec![];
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
        let pitch = match (item, block.get("facing")) {
            ("observer", Some("down")) | ("piston" | "sticky_piston", Some("up")) => 90,
            ("observer", Some("up")) | ("piston" | "sticky_piston", Some("down")) => -90,
            _ => 0,
        };
        let look = match item {
            _ if pitch != 0 => "north",
            "observer" => match block.get("facing") {
                Some(d @ ("east" | "west" | "north" | "south")) => d,
                _ => bail!("requires horizontal observer"),
            },
            "sticky_piston" | "piston" | "repeater" | "comparator" => match block.get("facing") {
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
            | "redstone_lamp" | "slime_block" | "honey_block" | "obsidian" | "note_block" => {
                "north"
            }
            _ => bail!("unsupported construction item {item}"),
        };
        let down = [*x, y - 1, *z];
        let (pos, face) = if placed.contains(&down) {
            (down, "up")
        } else if matches!(item, "stone" | "smooth_stone") && placed.contains(&[x - 1, *y, *z]) {
            ([x - 1, *y, *z], "east")
        } else if matches!(item, "stone" | "smooth_stone") && placed.contains(&[x + 1, *y, *z]) {
            ([x + 1, *y, *z], "west")
        } else if allow_stacks {
            let top = (0..*y)
                .rev()
                .find(|&h| placed.contains(&[*x, h, *z]))
                .context("vertical placement needs a footing or scaffold")?;
            for h in top + 1..*y {
                let at = [*x, h, *z];
                ensure!(s.block(at).is_air(), "temporary stack intersects design");
                let mut click = interaction(clicks.len(), Action::Place, [*x, h - 1, *z]);
                click.place = Some(PlaceInput {
                    item: "stone".into(),
                    face: "up".into(),
                    look: "north".into(),
                    pitch: 0,
                    hit: None,
                    sneak: true,
                });
                clicks.push(click);
                placed.insert(at);
                temporary.push(at);
            }
            (down, "up")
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
                pitch,
                hit: None,
                sneak: true,
            }),
        });
        if item == "repeater" {
            let delay = block.get("delay").unwrap_or("1").parse::<u32>()?;
            ensure!((1..=4).contains(&delay), "invalid repeater delay");
            for _ in 1..delay {
                clicks.push(interaction(clicks.len(), Action::Use, [*x, *y, *z]));
            }
        }
    }
    for at in temporary.into_iter().rev() {
        clicks.push(interaction(clicks.len(), Action::Destroy, at));
    }
    ensure!(
        !clicks.is_empty() && clicks.len() as u32 <= warmup,
        "allow at least one warmup tick for every placement"
    );
    base.blocks
        .retain(|(p, b)| p[1] == 0 || b.id == "minecraft:chest");
    Ok((base, clicks))
}

fn interaction(index: usize, action: Action, pos: [i32; 3]) -> Stimulus {
    Stimulus {
        tick: index as u32 + 1,
        action,
        pos,
        state: None,
        quiet: false,
        discard_contents: false,
        page: None,
        time: None,
        summon: None,
        place: None,
    }
}

/// A prelaid working platform one block below the artifact. Player actions
/// place the build, then break every support before the warmup is scored.
pub fn on_scaffold(s: &Schematic, warmup: u32) -> Result<(Schematic, Vec<Stimulus>)> {
    ensure!(
        s.block_entities.is_empty() && s.entities.is_empty(),
        "scaffold mode does not restore block entity data"
    );
    let [width, height, depth] = s.size;
    ensure!(
        width * depth <= 256 && height < 64,
        "scaffold bounds exceeded"
    );
    let mut blocks = vec![];
    let mut under = vec![];
    for x in 0..width {
        for z in 0..depth {
            let pos = [x, 0, z];
            under.push(pos);
            blocks.push((pos, BlockState::parse("stone")?));
        }
    }
    for ([x, y, z], b) in &s.blocks {
        blocks.push(([*x, y + 1, *z], b.clone()));
    }
    let elevated = Schematic::from_blocks([width, height + 1, depth], blocks);
    let (base, mut clicks) = place_with_stacks(&elevated, warmup, true)?;
    for pos in under {
        clicks.push(interaction(clicks.len(), Action::Destroy, pos));
    }
    ensure!(
        clicks.len() as u32 + 4 <= warmup,
        "need {} ticks for placement, scaffold removal and settling",
        clicks.len() + 4
    );
    Ok((base, clicks))
}

#[cfg(test)]
mod tests {
    use crate::{load, protocol::Protocol, simulate};
    use anyhow::Result;
    use std::path::Path;
    use tickwright_trace::Transform;

    #[test]
    fn vertical_builds_and_incomplete_retraction() -> Result<()> {
        for (file, protocol, ok) in [
            ("layout", "protocol", true),
            ("short", "short-protocol", false),
        ] {
            let s = load(Path::new(&format!("fixtures/vertical/{file}.json")))?;
            let raw = std::fs::read(format!("fixtures/vertical/{protocol}.json"))?;
            let p = serde_json::from_slice::<Protocol>(&raw)?.checked(&s)?;
            let f = p.prepare(&s)?;
            for t in Transform::all() {
                let trial = p.trial(&f, t)?;
                let score = trial.score(&simulate(&trial)?)?;
                assert_eq!(score.passed(), ok, "{score:?}");
                if !ok {
                    assert!(score.first_failure.as_deref().unwrap().contains("tick 146"));
                }
            }
        }
        Ok(())
    }
}
