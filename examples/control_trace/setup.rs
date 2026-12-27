//! Common quiet placement and neighbor updates for screening and capture replay.
use anyhow::{Result, ensure};
use tickwright_engine::{Level, Pos, Rules, blocks::Kind, level::flags};
use tickwright_trace::ResolvedFixture;

pub fn place(f: &ResolvedFixture, wait: u64) -> Result<Level> {
    let [x, y, z] = f.origin;
    let mut level = Level::new(Rules::for_version("26.3")?);
    let mut positions = Vec::new();
    const RAW: i32 = flags::CLIENTS
        | flags::KNOWN_SHAPE
        | flags::SUPPRESS_DROPS
        | flags::SKIP_BLOCK_ENTITY_SIDEEFFECTS
        | flags::SKIP_ON_PLACE;
    for (dx, dy, dz, s) in &f.blocks {
        let p = Pos::new(x + dx, y + dy, z + dz);
        let state = level.reg.parse(s)?;
        ensure!(level.kind(state) != Kind::Other, "unsupported {s}");
        level.set_block(p, state, RAW);
        positions.push(p);
    }
    for &p in &positions {
        if level.kind_at(p) == Kind::RedstoneWire {
            let updated = level.update_from_neighbour_shapes(level.get(p), p);
            level.set_block(p, updated, RAW);
        }
    }
    for p in positions {
        level.neighbor_changed(p, level.block(level.get(p)));
    }
    for _ in 0..wait {
        level.tick();
    }
    Ok(level)
}
