//! Redstonepedia test protocol on the pinned Tickwright Level API.
use anyhow::{Result, ensure};
use std::{fs, path::PathBuf};
use tickwright_engine::{
    Dir, Level, Pos, Rules,
    blocks::{self, Kind},
    level::flags,
    record::{Recorder, TraceRecorder},
    run,
};
use tickwright_trace::{Action, ResolvedFixture};

fn power(level: &Level, p: Pos, face: Dir) -> i32 {
    // Direction order = Down, Up, North, South, West, East. Bit 6 is the base.
    let mut mask = (level.has_signal(p, Dir::Down) as i32) << 6;
    for (i, direction) in Dir::ALL.into_iter().enumerate() {
        if direction != face && level.has_signal(p.offset(direction), direction) {
            mask |= 1 << i;
        }
        if direction != Dir::Down && level.has_signal(p.above().offset(direction), direction) {
            mask |= 1 << (i + 7);
        }
    }
    mask
}

fn execute(f: &ResolvedFixture, wait: u64) -> Result<serde_json::Value> {
    ensure!(
        f.stimuli.iter().all(|s| s.action == Action::Use),
        "expected lever input"
    );
    let [x, y, z] = f.origin;
    let [sx, sy, sz] = f.size;
    let m = f.margin;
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
    let mut initial: Vec<_> = level
        .non_air()
        .map(|(p, s)| (p.x - x, p.y - y, p.z - z, level.reg.format(s)))
        .collect();
    initial.sort();
    let min = Pos::new(x - m, y - m, z - m);
    let max = Pos::new(x + sx - 1 + m, y + sy - 1 + m, z + sz - 1 + m);
    level.recorder = Some(Recorder::Trace(TraceRecorder::new(
        Pos::new(x, y, z),
        min,
        max,
    )));
    let mut powers = Vec::new();
    for t in 0..=f.ticks {
        if t > 0 {
            if let Some(Recorder::Trace(r)) = level.recorder.as_mut() {
                r.tick = t;
            }
            for click in f.stimuli.iter().filter(|s| s.tick == t) {
                let [dx, dy, dz] = click.pos;
                let p = Pos::new(x + dx, y + dy, z + dz);
                let state = level.get(p);
                ensure!(level.kind(state) == Kind::Lever, "missing lever");
                blocks::use_without_item(&mut level, p, state);
            }
            level.tick();
        }
        ensure!(
            level.unsupported.is_none(),
            "unsupported at tick {t}: {:?}",
            level.unsupported
        );
        let mut frame = Vec::new();
        for (p, state) in level.non_air() {
            if matches!(level.kind(state), Kind::StickyPiston | Kind::Piston) {
                let face = level.dir(state, "facing");
                frame.push([p.x - x, p.y - y, p.z - z, power(&level, p, face)]);
            }
        }
        frame.sort_unstable();
        powers.push(frame);
    }
    let Some(Recorder::Trace(r)) = level.recorder.take() else {
        unreachable!()
    };
    let mut output = serde_json::json!({"fixture":f.id, "origin":f.origin, "ticks":f.ticks, "initial":initial,
                                    "entries":r.entries, "powers":powers});
    if f.id.ends_with("_00@r0") {
        let mut idle = f.clone();
        idle.stimuli.clear();
        idle.ticks = 20;
        let ordinary = run::run(&idle, "26.3")?;
        output["ordinary_paste_no_input"] = serde_json::to_value(ordinary.entries)?;
    }
    Ok(output)
}

fn main() -> Result<()> {
    let mut args = std::env::args_os().skip(1).map(PathBuf::from);
    let input = args.next().expect("fixture directory");
    let out = args.next().expect("engine output directory");
    fs::create_dir(&out)?;
    for entry in fs::read_dir(input)? {
        let path = entry?.path();
        if path.extension().is_none_or(|s| s != "json") {
            continue;
        }
        let fixture: serde_json::Value = serde_json::from_slice(&fs::read(&path)?)?;
        let wait = fixture["settle"].as_u64().unwrap_or(1);
        let f: ResolvedFixture = serde_json::from_value(fixture)?;
        let output = execute(&f, wait)
            .unwrap_or_else(|e| serde_json::json!({"unsupported":format!("{e:#}")}));
        fs::write(
            out.join(path.file_name().unwrap()),
            serde_json::to_vec(&output)?,
        )?;
    }
    Ok(())
}
