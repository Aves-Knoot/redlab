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
    // A vibration may still be travelling on a visually idle grid.
    // The pinned engine keeps this timing private. Its Debug form is
    // useful only within this search, never a persisted identifier.
    let mut sensors = Vec::new();
    for (p, b) in &w.block_entities {
        if let BlockEntity::Sculk(sensor) = b {
            sensors.push((p.x, p.y, format!("{sensor:?}")));
        }
    }
    sensors.sort_unstable();
    for item in sensors {
        item.hash(&mut hash);
    }
    hash.finish()
}

// A moving block can finish in the block-entity phase and enqueue a piston
// event after the event phase. The Level API does not expose this queue.
// Sample one idle tick on a clone to detect a further observable change.
fn stamp(w: &Level, width: usize, peek: bool) -> Result<(u64, u64)> {
    let now = signature(w, width);
    if !peek || !stable(w) {
        return Ok((now, now));
    }
    let mut future = w.clone();
    future.tick();
    ensure!(future.unsupported.is_none(), "{:?}", future.unsupported);
    Ok((now, signature(&future, width)))
}

fn flip(w: &mut Level, q: Point) -> Result<()> {
    let on = w.flag(w.get(pos(q)), "powered");
    switch(w, q, !on)
}

fn validate(w: &Level, r: &Request, horizon: u32) -> Result<()> {
    ensure!(
        (r.controls.len() == 1 || (r.linked && (2..=3).contains(&r.controls.len())))
            && r.prefix.is_empty()
            && (1..=if r.beam_seed == 0 { 100 } else { 190 }).contains(&horizon),
        "clocked search requires one lever or explicitly linked levers (up to three) and 1-100 ticks (190 for a seeded beam)"
    );
    let mut linked = HashSet::new();
    for &p in &r.controls {
        ensure!(
            linked.insert(p) && w.kind_at(pos(p)) == Kind::Lever,
            "distinct linked levers required"
        );
    }
    if let Some((p, lag)) = r.delayed {
        ensure!(
            lag <= 32 && linked.insert(p) && w.kind_at(pos(p)) == Kind::Lever,
            "invalid delayed lever"
        );
    }
    ensure!(
        r.fixed.len() <= 128 && r.fixed.windows(2).all(|s| s[0].0 <= s[1].0),
        "fixed clicks must be ordered"
    );
    let mut unique = HashSet::new();
    for &(at, p) in &r.fixed {
        ensure!(
            (1..=horizon).contains(&at)
                && !linked.contains(&p)
                && unique.insert((at, p))
                && w.kind_at(pos(p)) == Kind::Lever,
            "invalid fixed click"
        );
    }
    Ok(())
}

// Prefer stationary panels near the target and shorter programs.
// The left middle panel is particularly hard to retrieve in this rig.
// Deterministic noise keeps some temporarily worse paths in the beam.
fn rank(w: &Level, goal: &Grid, path: &[u32], seed: u64) -> u64 {
    let mut h = DefaultHasher::new();
    (seed, path).hash(&mut h);
    let a = h.finish();
    let mut score = 0u64;
    for (p, b) in w.non_air() {
        if goal.get(&[p.x, p.y]) == Some(&b) {
            continue;
        }
        score += match w.kind(b) {
            Kind::MovingPiston => 1,
            Kind::StickyPiston => 4,
            Kind::PistonHead => 2,
            _ if w.reg.name(b) == "minecraft:stone" => {
                if p.x == 1 && p.y == 4 {
                    18
                } else {
                    7
                }
            }
            _ => 0,
        };
    }
    score + (path.len() as u64) / 2 + a % (15 + seed % 5 * 7)
}

pub(super) fn search(
    start: Level,
    goal: &Grid,
    r: &Request,
    t: &Trial,
    horizon: u32,
) -> Result<Value> {
    validate(&start, r, horizon)?;
    let levers: Vec<_> = t
        .ports
        .iter()
        .map(|(q, _, _)| pos(*q))
        .filter(|&p| start.kind_at(p) == Kind::Lever)
        .collect();
    let width = t.bounds.unwrap()[0] as usize;
    let last = r.fixed.last().map_or(0, |s| s.0);
    let peek =
        r.beam_seed != 0 || r.lookahead || last > 0 || r.delayed.is_some() || r.controls.len() > 1;
    let mut seen = HashSet::from([(stamp(&start, width, peek)?, 0, 0, 0u64)]);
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
            // Replay fixed actions before the delayed and linked inputs.
            let mut w = w;
            for &(_, p) in r.fixed.iter().filter(|s| s.0 == tick) {
                flip(&mut w, p)?;
            }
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
                    path.push(tick);
                }
                let mut queued = 0u64;
                if let Some((p, lag)) = r.delayed {
                    if tick >= lag && path.contains(&(tick - lag)) {
                        flip(&mut world, p)?;
                    }
                    // One bit per outstanding copy, indexed by the age of
                    // the original toggle. A pending copy precludes a hit.
                    for &time in path.iter().rev().take_while(|&&t| tick - t < lag) {
                        queued |= 1u64 << (tick - time);
                    }
                }
                if change {
                    for &p in &r.controls {
                        flip(&mut world, p)?;
                    }
                }
                evaluations += 1;
                let result = advance(&mut world, t.bounds);
                ensure!(world.unsupported.is_none(), "{:?}", world.unsupported);
                if result.is_err() {
                    escapes += 1;
                    continue;
                }
                if levers.iter().any(|&p| {
                    world.kind_at(p) != Kind::Lever
                        || !tickwright_engine::blocks::placement::state_can_survive(
                            &world,
                            p,
                            world.get(p),
                        )
                }) {
                    continue;
                }
                let id = stamp(&world, width, peek)?;
                if !seen.insert((id, age, tick.min(last), queued)) {
                    continue;
                }
                if tick >= last && queued == 0 && stable(&world) && id.0 == id.1 {
                    let diff = goal
                        .iter()
                        .filter(|&(&p, &s)| world.get(pos(p)) != s)
                        .count()
                        + world
                            .non_air()
                            .filter(|(p, _)| !goal.contains_key(&[p.x, p.y]))
                            .count();
                    if diff == 0 && persists(&world, goal)? {
                        return Ok(
                            json!({"status":"reached","clicks":path,"depth":tick,"evaluations":evaluations,"escapes":escapes,"peak":peak,"dropped":dropped}),
                        );
                    }
                    if closest.is_none_or(|n| diff < n) {
                        closest = Some(diff);
                        best = path.clone();
                    }
                }
                if r.beam_seed != 0 || next.len() < r.limit {
                    next.push((world, path));
                } else {
                    dropped += 1;
                }
            }
        }
        if next.len() > r.limit {
            dropped += next.len() - r.limit;
            let ranks: Vec<_> = next
                .iter()
                .enumerate()
                .map(|(i, (w, p))| (rank(w, goal, p, r.beam_seed), i))
                .collect();
            let cut = *ranks.clone().select_nth_unstable(r.limit).1;
            let mut it = ranks.iter();
            next.retain(|_| *it.next().unwrap() < cut);
        }
        peak = peak.max(next.len());
        layer = next;
    }
    Ok(
        json!({"status":"miss","closest":closest,"best":best,"evaluations":evaluations,"depth":depth,"escapes":escapes,"peak":peak,"dropped":dropped}),
    )
}
