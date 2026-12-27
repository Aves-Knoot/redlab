//! Try the same lever toggles on both endpoints, with independent world histories.
//! A hit needs a separate continuous replay: the worlds here have fresh clocks.
use super::*;
use std::hash::{DefaultHasher, Hash, Hasher};

type Program = Vec<[u32; 2]>; // game tick, 1-based entry in controls
type Pair = (Level, Level, Program);

fn cost(level: &Level, goal: &Grid) -> u64 {
    level
        .non_air()
        .map(|(p, b)| {
            if Some(&b) == goal.get(&[p.x, p.y]) {
                return 0;
            }
            // Lower-assembly search. Penalize moving the upper assembly.
            let extra = if p.y >= 5 { 12 } else { 0 };
            extra
                + match level.kind(b) {
                    Kind::MovingPiston => 1,
                    Kind::StickyPiston => 4,
                    Kind::Lever | Kind::RedstoneWire | Kind::Observer => 0,
                    _ => 3,
                }
        })
        .sum()
}

fn trim(layer: &mut Vec<Pair>, limit: usize, closed: &Grid, open: &Grid) -> usize {
    if layer.len() <= limit {
        return 0;
    }
    let before = layer.len();
    let ranks: Vec<_> = layer
        .iter()
        .enumerate()
        .map(|(i, (a, b, path))| {
            let mut h = DefaultHasher::new();
            path.hash(&mut h);
            let tie = h.finish();
            // A deterministic perturbation keeps some less advanced states alive.
            (
                cost(a, open) + cost(b, closed) + path.len() as u64 + tie % 37,
                tie,
                i,
            )
        })
        .collect();
    let cut = *ranks.clone().select_nth_unstable(limit).1;
    let mut keys = ranks.iter();
    layer.retain(|_| *keys.next().unwrap() < cut);
    before - layer.len()
}

fn difference(level: &Level, goal: &Grid) -> usize {
    goal.iter()
        .filter(|&(&p, &s)| level.get(pos(p)) != s)
        .count()
        + level
            .non_air()
            .filter(|(p, _)| !goal.contains_key(&[p.x, p.y]))
            .count()
}

pub(super) fn search(
    start: Level,
    closed: &Grid,
    open: &Grid,
    r: &Request,
    t: &Trial,
    horizon: u32,
) -> Result<Value> {
    ensure!(
        (1..=2).contains(&r.controls.len())
            && r.prefix.is_empty()
            && (1..=100).contains(&horizon)
            && matches!(t.bounds, Some([6, 9] | [7, 9]))
            && r.limit <= 2100
            && !r.pairs
            && r.short.is_empty(),
        "swap expects one or two levers, 6x9 or 7x9, up to 100 ticks and width 2100"
    );
    for &q in &r.controls {
        ensure!(
            start.kind_at(pos(q)) == Kind::Lever && closed.get(&q) == open.get(&q),
            "swap requires the same starting levers"
        );
    }
    let mut reverse = Level::new(Rules::for_version("26.3")?);
    initialize(&mut reverse, t, open)?;
    ensure!(reverse.unsupported.is_none(), "{:?}", reverse.unsupported);
    if !correct(&reverse, open) {
        return Ok(json!({"status":"unstable"}));
    }
    let width = t.bounds.unwrap()[0] as usize;
    let key = |a: &Level, b: &Level| (clocked::signature(a, width), clocked::signature(b, width));
    let mut seen = HashSet::from([(key(&start, &reverse), 0)]);
    let mut layer: Vec<Pair> = vec![(start, reverse, vec![])];
    let (mut depth, mut evaluations, mut escapes, mut merged, mut dropped, mut peak) =
        (0, 0, 0, 0, 0, 1);
    let mut detached = 0;
    let mut closest = None;
    let mut best = vec![];
    for tick in 1..=horizon {
        if layer.is_empty() {
            break;
        }
        depth = tick;
        let mut next = vec![];
        for (w, z, clicks) in layer {
            for change in 0..=r.controls.len() {
                if change > 0 && clicks.len() == r.depth {
                    continue;
                }
                let Some(age) = r.age(tick, clicks.last().map(|c| c[0]), change > 0) else {
                    continue;
                };
                let (mut a, mut b, mut path) = (w.clone(), z.clone(), clicks.clone());
                if change > 0 {
                    let q = r.controls[change - 1];
                    let active = a.flag(a.get(pos(q)), "powered");
                    switch(&mut a, q, !active)?;
                    switch(&mut b, q, !active)?;
                    path.push([tick, change as u32]);
                }
                evaluations += 1;
                let f = advance(&mut a, t.bounds);
                let g = advance(&mut b, t.bounds);
                ensure!(
                    a.unsupported.is_none() && b.unsupported.is_none(),
                    "{:?} {:?}",
                    a.unsupported,
                    b.unsupported
                );
                if f.is_err() || g.is_err() {
                    escapes += 1;
                    continue;
                }
                // A pushed support can break a switch. Reject this branch without
                // invalidating independent paths that left both inputs intact.
                if r.controls.iter().any(|&q| {
                    let p = pos(q);
                    a.get(p) != b.get(p)
                        || a.kind_at(p) != Kind::Lever
                        || [&a, &b].iter().any(|w| {
                            !tickwright_engine::blocks::placement::state_can_survive(w, p, w.get(p))
                        })
                }) {
                    detached += 1;
                    continue;
                }
                let pair = key(&a, &b);
                if pair.0 == pair.1 {
                    merged += 1;
                    continue;
                }
                if !seen.insert((pair, age)) {
                    continue;
                }
                if stable(&a) && stable(&b) {
                    let diff = difference(&a, open) + difference(&b, closed);
                    if diff == 0 && persists(&a, open)? && persists(&b, closed)? {
                        return Ok(
                            json!({"status":"reached","clicks":path,"depth":tick,"evaluations":evaluations,"escapes":escapes,"merged":merged,"detached":detached,"peak":peak,"dropped":dropped}),
                        );
                    }
                    if closest.is_none_or(|n| diff < n) {
                        closest = Some(diff);
                        best = path.clone();
                    }
                }
                next.push((a, b, path));
            }
        }
        dropped += trim(&mut next, r.limit, closed, open);
        peak = peak.max(next.len());
        layer = next;
    }
    Ok(
        json!({"status":"miss","closest":closest,"best":best,"evaluations":evaluations,"depth":depth,"escapes":escapes,"merged":merged,"detached":detached,"peak":peak,"dropped":dropped}),
    )
}
