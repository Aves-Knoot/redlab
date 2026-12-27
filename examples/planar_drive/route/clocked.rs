//! Bounded breadth search in game ticks. Repeatable replay remains mandatory.
//! The key omits, among other things, torch history and block-entity tick order.
use super::*;
use std::hash::{DefaultHasher, Hash, Hasher};
use tickwright_engine::blocks::BlockEntity;

pub(super) fn signature(w: &Level, width: usize) -> u64 {
    let mut hash = DefaultHasher::new();
    fingerprint(w, width).hash(&mut hash);
    for (p, block, trigger, priority) in w.pending_block_ticks() {
        (p.x, p.y, block.0, trigger - w.game_time, priority).hash(&mut hash);
    }
    let mut payloads: Vec<_> = w
        .block_entities
        .iter()
        .filter_map(|(p, b)| {
            if let BlockEntity::Piston(m) = b {
                Some((
                    p.x,
                    p.y,
                    m.moved_state.0,
                    m.extending,
                    m.is_source_piston,
                    m.progress.to_bits(),
                    m.progress_o.to_bits(),
                ))
            } else {
                None
            }
        })
        .collect();
    payloads.sort_unstable();
    payloads.hash(&mut hash);
    hash.finish()
}

pub(super) fn search(
    start: Level,
    goal: &Grid,
    r: &Request,
    t: &Trial,
    horizon: u32,
) -> Result<Value> {
    ensure!(
        r.controls.len() == 1 && r.prefix.is_empty() && (1..=100).contains(&horizon),
        "clocked search requires one lever and 1-100 ticks"
    );
    let q = r.controls[0];
    ensure!(
        start.kind_at(pos(q)) == Kind::Lever,
        "clocked search only uses levers"
    );
    let width = t.bounds.unwrap()[0] as usize;
    let mut seen = HashSet::from([(signature(&start, width), 0)]);
    let mut layer = vec![(start, Vec::<u32>::new())];
    let mut best = Vec::new();
    let mut closest = None;
    let mut evaluations = 0;
    let mut escapes = 0;
    let mut dropped = 0;
    let mut peak = 1;
    let mut depth = 0;
    for tick in 1..=horizon {
        if layer.is_empty() {
            break;
        }
        depth = tick;
        let mut next = vec![];
        for (w, clicks) in layer {
            for change in [false, true] {
                if change && clicks.len() == r.depth {
                    continue;
                }
                let Some(age) = r.age(tick, clicks.last().copied(), change) else {
                    continue;
                };
                let mut world = w.clone();
                let mut path = clicks.clone();
                if change {
                    let active = world.flag(world.get(pos(q)), "powered");
                    switch(&mut world, q, !active)?;
                    path.push(tick);
                }
                evaluations += 1;
                let result = advance(&mut world, t.bounds);
                ensure!(world.unsupported.is_none(), "{:?}", world.unsupported);
                if result.is_err() {
                    escapes += 1;
                    continue;
                }
                if !seen.insert((signature(&world, width), age)) {
                    continue;
                }
                if stable(&world) {
                    let diff = goal
                        .iter()
                        .filter(|&(&p, &s)| world.get(pos(p)) != s)
                        .count()
                        + world
                            .non_air()
                            .filter(|(p, _)| !goal.contains_key(&[p.x, p.y]))
                            .count();
                    if diff == 0 {
                        return Ok(
                            json!({"status":"reached","clicks":path,"depth":tick,"evaluations":evaluations,"escapes":escapes,"peak":peak,"dropped":dropped}),
                        );
                    }
                    if closest.is_none_or(|n| diff < n) {
                        closest = Some(diff);
                        best = path.clone();
                    }
                }
                if next.len() < r.limit {
                    next.push((world, path));
                } else {
                    dropped += 1;
                }
            }
        }
        peak = peak.max(next.len());
        layer = next;
    }
    Ok(
        json!({"status":"miss","closest":closest,"best":best,"evaluations":evaluations,"depth":depth,"escapes":escapes,"peak":peak,"dropped":dropped}),
    )
}
