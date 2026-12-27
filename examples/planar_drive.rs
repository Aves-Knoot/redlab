//! Diagnostic only. Toggle supported levers or force directional observer outputs.
//! The controller does not exist in this model. No competitive volume is scored.
use anyhow::{Result, bail, ensure};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::BTreeMap,
    io::{self, BufRead},
};
use tickwright_engine::{Dir, Level, Pos, Rules, blocks::Kind, level::flags};
#[path = "planar_drive/route.rs"]
mod route;
type Point = [i32; 2];
#[derive(Deserialize)]
struct Trial {
    states: Vec<Vec<(i32, i32, String)>>,
    ports: Vec<(Point, Point, bool)>,
    steps: Vec<Vec<(Point, char)>>,
    delay: u32,
    pulse: u32,
    cycles: u32,
    #[serde(default)]
    levers: BTreeMap<String, String>,
    #[serde(default)]
    checkpoints: Option<Vec<usize>>,
    #[serde(default)]
    durations: Vec<u32>,
    #[serde(default)]
    bounds: Option<Point>,
    #[serde(default)]
    route: Option<route::Request>,
}
fn pos([x, y]: Point) -> Pos {
    Pos::new(x, y, 0)
}
fn direction([x, y]: Point, [u, v]: Point) -> Result<&'static str> {
    Ok(match (x - u, y - v) {
        (1, 0) => "east",
        (-1, 0) => "west",
        (0, 1) => "up",
        (0, -1) => "down",
        _ => bail!("nonadjacent output"),
    })
}
fn switch(w: &mut Level, q: Point, on: bool) -> Result<()> {
    let p = pos(q);
    let old = w.get(p);
    if w.kind(old) == Kind::Lever {
        ensure!(
            tickwright_engine::blocks::placement::state_can_survive(w, p, old),
            "lost lever support"
        );
        ensure!(w.flag(old, "powered") != on, "unexpected lever state");
        tickwright_engine::blocks::use_without_item(w, p, old);
        return Ok(());
    }
    ensure!(w.kind(old) == Kind::Observer, "missing output");
    ensure!(w.flag(old, "powered") != on, "unexpected power at {q:?}");
    let facing = w.dir(old, "facing");
    let back = p.offset(facing.opposite());
    let block = w.block(old);
    w.set_block(p, w.with_bool(old, "powered", on), flags::CLIENTS);
    let orientation = w.initial_orientation(Some(facing.opposite()), Some(Dir::Up));
    w.neighbor_changed_oriented(back, block, orientation);
    w.update_neighbors_except_oriented(back, block, facing, orientation);
    Ok(())
}
fn advance(w: &mut Level, bounds: Option<Point>) -> Result<()> {
    w.tick();
    if let Some([width, height]) = bounds {
        ensure!(
            w.non_air()
                .all(|(p, _)| p.z == 0 && (0..width).contains(&p.x) && (0..height).contains(&p.y)),
            "motion outside bounds"
        );
    }
    Ok(())
}
type Grid = BTreeMap<Point, tickwright_engine::registry::StateId>;
fn populate(
    w: &Level,
    t: &Trial,
    face: &BTreeMap<Point, &str>,
    on: &BTreeMap<Point, bool>,
    expected: &mut Grid,
) -> Result<()> {
    for (p, active) in on {
        let key = format!("{},{}", p[0], p[1]);
        let s = if let Some(mount) = t.levers.get(&key) {
            let (side, facing) = match mount.as_str() {
                "floor" | "ceiling" => (mount.as_str(), "east"),
                "east" | "west" => ("wall", mount.as_str()),
                _ => bail!("unknown lever mount"),
            };
            w.reg.parse(&format!(
                "minecraft:lever[face={side},facing={facing},powered={active}]"
            ))?
        } else {
            w.reg.parse(&format!(
                "minecraft:observer[facing={},powered={active}]",
                face[p]
            ))?
        };
        ensure!(expected.insert(*p, s).is_none(), "drive in swept space");
    }
    Ok(())
}
fn initialize(w: &mut Level, t: &Trial, expected: &Grid) -> Result<()> {
    let raw = flags::CLIENTS
        | flags::KNOWN_SHAPE
        | flags::SUPPRESS_DROPS
        | flags::SKIP_BLOCK_ENTITY_SIDEEFFECTS
        | flags::SKIP_ON_PLACE;
    for (&q, &s) in expected {
        w.set_block(pos(q), s, raw);
    }
    for (&q, &s) in expected {
        if w.kind(s) == Kind::Lever {
            ensure!(
                tickwright_engine::blocks::placement::state_can_survive(w, pos(q), s),
                "unsupported lever"
            );
        }
        w.neighbor_changed(pos(q), w.block(s));
    }
    for _ in 0..t.delay {
        advance(w, t.bounds)?;
    }
    Ok(())
}
fn run(t: Trial) -> Result<Value> {
    ensure!(
        (3..=40).contains(&t.delay)
            && (1..t.delay).contains(&t.pulse)
            && (1..=16).contains(&t.cycles)
            && (1..=128).contains(&t.steps.len())
            && t.states.len() == t.steps.len() + 1,
        "invalid schedule"
    );
    let mut w = Level::new(Rules::for_version("26.3")?);
    let mut grids = vec![];
    for grid in &t.states {
        let mut g = BTreeMap::new();
        for (x, y, b) in grid {
            ensure!(g.insert([*x, *y], w.reg.parse(b)?).is_none(), "overlap");
        }
        grids.push(g);
    }
    ensure!(grids.first() == grids.last(), "no reset");
    let mut on = BTreeMap::new();
    let mut face = BTreeMap::new();
    for &(q, r, initial) in &t.ports {
        ensure!(on.insert(q, initial).is_none(), "duplicate source");
        face.insert(q, direction(q, r)?);
    }
    ensure!(
        t.levers
            .keys()
            .all(|k| on.keys().any(|p| *k == format!("{},{}", p[0], p[1]))),
        "missing lever site"
    );
    if let Some(stages) = &t.checkpoints {
        ensure!(
            !stages.is_empty() && stages.iter().all(|&i| i < grids.len()),
            "invalid checkpoint"
        );
    }
    if let Some(r) = &t.route {
        return route::find(r, &t, w, grids, &face, on);
    }
    let mut completed = 0;
    let mut checked = 0;
    for cycle in 0..t.cycles {
        for (i, grid) in grids.iter().enumerate() {
            let mut expected = grid.clone();
            if i > 0 {
                let step = &t.steps[i - 1];
                for &(p, op) in step {
                    ensure!(
                        matches!(op, '+' | '-' | '!') && on.contains_key(&p),
                        "invalid drive"
                    );
                    switch(&mut w, p, op != '-')?;
                    on.insert(p, op == '+');
                }
                let duration = if t.durations.is_empty() {
                    t.delay
                } else {
                    ensure!(t.durations.len() == t.steps.len(), "wrong stage count");
                    let n = t.durations[i - 1];
                    ensure!(
                        (1..=40).contains(&n)
                            && (n > t.pulse || step.iter().all(|(_, op)| *op != '!')),
                        "invalid stage duration"
                    );
                    n
                };
                for dt in 0..duration {
                    if dt == t.pulse {
                        for &(p, op) in step {
                            if op == '!' {
                                switch(&mut w, p, false)?;
                            }
                        }
                    }
                    advance(&mut w, t.bounds)?;
                }
            }
            populate(&w, &t, &face, &on, &mut expected)?;
            if cycle == 0 && i == 0 {
                initialize(&mut w, &t, &expected)?;
            }
            ensure!(w.unsupported.is_none(), "{:?}", w.unsupported);
            let mut diff = vec![];
            for (&q, &s) in &expected {
                let actual = w.get(pos(q));
                if actual != s {
                    diff.push(json!([q, w.reg.format(s), w.reg.format(actual)]));
                }
            }
            for (p, s) in w.non_air() {
                if p.z != 0 || !expected.contains_key(&[p.x, p.y]) {
                    diff.push(json!([[p.x, p.y, p.z], "air", w.reg.format(s)]));
                }
            }
            let pending = w.pending_block_ticks().len();
            if (i == 0
                || i + 1 == grids.len()
                || t.checkpoints.as_ref().is_none_or(|c| c.contains(&i)))
                && (!diff.is_empty() || pending != 0)
            {
                return Ok(
                    json!({"status":"mismatch","cycle":cycle+1,"stage":i,"completed":completed,"diff":diff,"pending":pending}),
                );
            }
            if i > 0 {
                if i + 1 == grids.len() || t.checkpoints.as_ref().is_none_or(|c| c.contains(&i)) {
                    checked += 1;
                }
                completed += 1;
            }
        }
    }
    if t.checkpoints.is_some() {
        return Ok(json!({"status":"matched","completed":completed,"checked":checked}));
    }
    Ok(json!({"status":"matched","completed":completed}))
}
fn main() -> Result<()> {
    for line in io::stdin().lock().lines() {
        let t = serde_json::from_str(&line?)?;
        println!(
            "{}",
            run(t).unwrap_or_else(|e| json!({"status":"error","reason":e.to_string()}))
        );
    }
    Ok(())
}
