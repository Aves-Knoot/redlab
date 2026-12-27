//! Bounded rewiring experiment. Replace the commands between specified checkpoints.
//! Deduplication is a heuristic. Always replay accepted paths from the original start.
#[path = "route/clocked.rs"]
mod clocked;
#[path = "route/swap.rs"]
mod swap;
use super::*;
use std::collections::{HashSet, VecDeque};

#[derive(Deserialize)]
pub(super) struct Request {
    from: usize,
    to: usize,
    controls: Vec<Point>,
    depth: usize,
    limit: usize,
    #[serde(default)]
    pairs: bool,
    #[serde(default)]
    prefix: Vec<(Point, char)>,
    #[serde(default)]
    short: Vec<u32>,
    #[serde(default)]
    clocked: Option<u32>,
    #[serde(default)]
    swap: bool,
    #[serde(default)]
    gaps: Vec<u32>,
    #[serde(default)]
    fixed: Vec<(u32, Point)>,
    #[serde(default)]
    delayed: Option<(Point, u32)>,
    #[serde(default)]
    lookahead: bool,
    #[serde(default)]
    linked: bool,
    #[serde(default)]
    beam_seed: u64,
}
impl Request {
    // Constrained programs start on tick one. Include the age of the last
    // click in the deduplication key: it determines which actions are legal.
    // Permit ten extra ticks of settling past the last possible next click.
    fn age(&self, tick: u32, last: Option<u32>, toggle: bool) -> Option<u32> {
        let Some(&max) = self.gaps.last() else {
            return Some(0);
        };
        let Some(previous) = last else {
            return toggle.then_some(1);
        };
        let gap = tick - previous;
        if toggle {
            self.gaps.contains(&gap).then_some(1)
        } else {
            (gap < max + 10).then_some(gap + 1)
        }
    }
}
type Action = Vec<(Point, char)>;
type Path = Vec<(Action, u32)>;

fn fingerprint(w: &Level, width: usize) -> [u32; 90] {
    std::array::from_fn(|i| w.get(pos([(i % width) as i32, (i / width) as i32])).0)
}
fn stable(w: &Level) -> bool {
    w.pending_block_ticks().is_empty() && w.non_air().all(|(_, s)| w.kind(s) != Kind::MovingPiston)
}
fn correct(w: &Level, goal: &Grid) -> bool {
    stable(w) && w.non_air().count() == goal.len() && goal.iter().all(|(&p, &s)| w.get(pos(p)) == s)
}
// Recheck the exact grid after a tick without inputs. A piston event
// queued after the event phase is invisible to pending_block_ticks().
fn persists(w: &Level, goal: &Grid) -> Result<bool> {
    let mut future = w.clone();
    future.tick();
    ensure!(future.unsupported.is_none(), "{:?}", future.unsupported);
    Ok(correct(&future, goal))
}
fn apply(w: &mut Level, actions: &Action, dur: u32, t: &Trial) -> Result<()> {
    for &(p, op) in actions {
        ensure!(matches!(op, '+' | '-' | '!'), "unknown operation");
        switch(w, p, op != '-')?;
    }
    for tick in 0..dur {
        if tick == t.pulse {
            for &(p, op) in actions {
                if op == '!' {
                    switch(w, p, false)?
                }
            }
        }
        advance(w, t.bounds)?;
        ensure!(w.unsupported.is_none(), "unsupported");
    }
    Ok(())
}
fn actions(w: &Level, r: &Request, delay: u32) -> Vec<(Action, u32)> {
    let mut candidates = Vec::with_capacity(48);
    let mut toggles = vec![];
    for &p in &r.controls {
        let s = w.get(pos(p));
        if !matches!(w.kind(s), Kind::Lever | Kind::Observer) {
            continue;
        }
        let on = w.flag(s, "powered");
        toggles.push((p, if on { '-' } else { '+' }));
        if !on {
            candidates.push((vec![(p, '!')], delay));
        }
    }
    for &a in &toggles {
        candidates.push((vec![a], delay));
        if r.pairs {
            for &b in &toggles {
                if b != a {
                    candidates.push((vec![a, b], delay));
                }
            }
        }
    }
    for &dt in &r.short {
        if dt < delay {
            for &a in &toggles {
                candidates.push((vec![a], dt));
            }
        }
    }
    if !r.short.is_empty() {
        candidates.push((vec![], delay));
    }
    candidates
}

pub(super) fn find(
    r: &Request,
    t: &Trial,
    mut w: Level,
    mut grids: Vec<Grid>,
    face: &BTreeMap<Point, &str>,
    mut on: BTreeMap<Point, bool>,
) -> Result<Value> {
    ensure!(
        r.gaps.is_empty()
            || (r.clocked.is_some()
                && r.gaps.len() <= 16
                && r.gaps.iter().all(|g| (1..=40).contains(g))
                && r.gaps.windows(2).all(|w| w[0] < w[1])),
        "gaps require a clocked search and up to 16 increasing intervals in 1..40"
    );
    ensure!(
        (r.fixed.is_empty()
            && r.delayed.is_none()
            && !r.lookahead
            && !r.linked
            && r.beam_seed == 0)
            || (r.clocked.is_some() && !r.swap),
        "synchronized inputs require a single-direction clocked search"
    );
    let depth_limit = if r.swap || r.beam_seed > 0 { 36 } else { 16 };
    ensure!(
        !r.swap || r.clocked.is_some(),
        "swap requires clocked horizon"
    );
    ensure!(
        r.from < r.to
            && r.to < grids.len()
            && (1..=depth_limit).contains(&r.depth)
            && (1..=4096).contains(&r.limit)
            && r.controls.len() <= 10
            && r.short.len() <= 8
            && r.short.iter().all(|n| *n > 0 && *n < t.delay)
            && matches!(
                t.bounds,
                Some([7, 7] | [7, 8] | [6, 9] | [9, 6] | [7, 9] | [9, 10])
            ),
        "bad route bounds"
    );
    ensure!(
        r.controls.iter().all(|q| on.contains_key(q))
            && r.prefix
                .iter()
                .all(|(q, op)| on.contains_key(q) && matches!(op, '+' | '-')),
        "unknown control"
    );
    // Infer the target switch configuration from the supplied reference schedule.
    for (i, grid) in grids.iter_mut().enumerate().take(r.to + 1) {
        if i > 0 {
            for &(p, op) in &t.steps[i - 1] {
                ensure!(on.insert(p, op == '+').is_some(), "unknown command");
            }
        }
        if i == r.from || i == r.to {
            populate(&w, t, face, &on, grid)?;
        }
    }
    initialize(&mut w, t, &grids[r.from])?;
    ensure!(w.unsupported.is_none(), "{:?}", w.unsupported);
    if !correct(&w, &grids[r.from]) {
        return Ok(json!({"status":"unstable"}));
    }
    if let Some(horizon) = r.clocked {
        if r.swap {
            return swap::search(w, &grids[r.from], &grids[r.to], r, t, horizon);
        }
        return clocked::search(w, &grids[r.to], r, t, horizon);
    }
    apply(&mut w, &r.prefix, 0, t)?;
    let mut queue = VecDeque::from([(w, Path::new())]);
    let mut visited = HashSet::new();
    let mut evaluations = 0;
    let mut rejected = 0;
    let mut closest = None;
    let mut best = Path::new();
    let mut expanded = 0;
    while let Some((w, history)) = queue.pop_front() {
        if expanded >= r.limit {
            break;
        }
        expanded += 1;
        for (changes, duration) in actions(&w, r, t.delay) {
            let mut next = w.clone();
            evaluations += 1;
            if apply(&mut next, &changes, duration, t).is_err() {
                if let Some(reason) = next.unsupported {
                    bail!("unsupported {reason}");
                }
                rejected += 1;
                continue;
            }
            let mut path = history.clone();
            path.push((changes, duration));
            let settled = stable(&next);
            if settled && correct(&next, &grids[r.to]) && persists(&next, &grids[r.to])? {
                return Ok(
                    json!({"status":"reached","path":path,"evaluations":evaluations,"expanded":expanded,"rejected":rejected}),
                );
            }
            if settled {
                let difference = grids[r.to]
                    .iter()
                    .filter(|&(&p, &s)| next.get(pos(p)) != s)
                    .count()
                    + next
                        .non_air()
                        .filter(|(p, _)| !grids[r.to].contains_key(&[p.x, p.y]))
                        .count();
                if closest.is_none_or(|n| difference < n) {
                    closest = Some(difference);
                    best = path.clone();
                }
            }
            if path.len() >= r.depth || queue.len() + expanded >= r.limit {
                continue;
            }
            if !settled && duration >= t.delay {
                continue;
            }
            let key = (
                fingerprint(&next, t.bounds.unwrap()[0] as usize),
                if settled { 0 } else { duration },
            );
            if visited.insert(key) {
                queue.push_back((next, path))
            }
        }
    }
    Ok(
        json!({"status":"miss","evaluations":evaluations,"expanded":expanded,"rejected":rejected,"best":best,"closest":closest}),
    )
}
