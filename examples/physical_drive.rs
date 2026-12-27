//! Batch prescreen for wired fixtures. Only Java replay grades promoted trials.
#[path = "control_trace/setup.rs"]
mod setup;
use anyhow::{Result, ensure};
use serde::Deserialize;
use serde_json::{Value, json};
use std::io::{self, BufRead};
use tickwright_engine::{
    Pos,
    blocks::{self, Kind},
};
use tickwright_trace::{Action, ResolvedFixture};

#[derive(Deserialize)]
struct Request {
    fixture: ResolvedFixture,
    open: Vec<(i32, i32, i32, String)>,
    deadlines: Vec<u32>,
}

fn test(r: Request) -> Result<Value> {
    let f = &r.fixture;
    let [x, y, z] = f.origin;
    let [w, h, d] = f.size;
    let mut world = setup::place(f, 1)?;
    ensure!(
        !r.deadlines.is_empty()
            && r.deadlines.last() == Some(&f.ticks)
            && r.deadlines[0] > 0
            && r.deadlines.windows(2).all(|p| p[0] < p[1]),
        "bad checkpoints"
    );
    ensure!(
        f.stimuli.windows(2).all(|p| p[0].tick < p[1].tick)
            && f.stimuli
                .iter()
                .all(|e| e.tick > 0 && e.tick <= f.ticks && e.action == Action::Use),
        "bad clicks"
    );
    let mut targets = Vec::new();
    for cells in [&f.blocks, &r.open] {
        let mut grid = std::collections::BTreeMap::new();
        for (a, b, c, s) in cells {
            ensure!(
                (0..w).contains(a) && (0..h).contains(b) && (0..d).contains(c),
                "outside target"
            );
            let state = world.reg.parse(s)?;
            ensure!(
                world.kind(state) != Kind::Other && grid.insert([*a, *b, *c], state).is_none(),
                "bad target"
            );
        }
        targets.push(grid);
    }
    let mut clicks = f.stimuli.iter().peekable();
    let mut checked = 0;
    for tick in 0..=f.ticks {
        if tick > 0 {
            if let Some(e) = clicks.next_if(|e| e.tick == tick) {
                let [a, b, c] = e.pos;
                let p = Pos::new(x + a, y + b, z + c);
                let state = world.get(p);
                if world.kind(state) != Kind::Lever
                    || !blocks::placement::state_can_survive(&world, p, state)
                {
                    return Ok(json!({"status":"lost","tick":tick}));
                }
                blocks::use_without_item(&mut world, p, state);
            }
            world.tick();
        }
        ensure!(world.unsupported.is_none(), "{:?}", world.unsupported);
        if world.non_air().any(|(p, _)| {
            !(0..w).contains(&(p.x - x))
                || !(0..h).contains(&(p.y - y))
                || !(0..d).contains(&(p.z - z))
        }) {
            return Ok(json!({"status":"escaped","tick":tick}));
        }
        if tick == 0 || tick == r.deadlines[checked] {
            let target = &targets[if tick == 0 { 0 } else { (checked + 1) % 2 }];
            let mut diff: Vec<_> = target
                .iter()
                .filter_map(|(&[a, b, c], &s)| {
                    (world.get(Pos::new(x + a, y + b, z + c)) != s).then_some([a, b, c])
                })
                .collect();
            diff.extend(
                world
                    .non_air()
                    .map(|(p, _)| [p.x - x, p.y - y, p.z - z])
                    .filter(|p| !target.contains_key(p)),
            );
            let pending = world.pending_block_ticks().len();
            if !diff.is_empty() || pending != 0 {
                diff.sort_unstable();
                return Ok(json!({"status":"mismatch","tick":tick,"diff":diff,"pending":pending}));
            }
            if tick != 0 {
                checked += 1;
            }
        }
    }
    Ok(json!({"status":"matched","checked":checked}))
}
fn main() -> Result<()> {
    for line in io::stdin().lock().lines() {
        let r = serde_json::from_str(&line?)?;
        println!(
            "{}",
            test(r).unwrap_or_else(|e| json!({"status":"error","reason":format!("{e:#}")}))
        );
    }
    Ok(())
}
