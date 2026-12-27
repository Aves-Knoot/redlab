//! Diagnostic only. Independently switch observer outputs as ideal power ports.
//! The controller does not exist in this model. No competitive volume is scored.
use anyhow::{Result, bail, ensure};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::BTreeMap,
    io::{self, BufRead},
};
use tickwright_engine::{Dir, Level, Pos, Rules, blocks::Kind, level::flags};
type Point = [i32; 2];
#[derive(Deserialize)]
struct Trial {
    states: Vec<Vec<(i32, i32, String)>>,
    ports: Vec<(Point, Point, bool)>,
    steps: Vec<Vec<(Point, char)>>,
    delay: u32,
    pulse: u32,
    cycles: u32,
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
    for (q, r, initial) in t.ports {
        ensure!(on.insert(q, initial).is_none(), "duplicate source");
        face.insert(q, direction(q, r)?);
    }
    let mut completed = 0;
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
                for dt in 0..t.delay {
                    if dt == t.pulse {
                        for &(p, op) in step {
                            if op == '!' {
                                switch(&mut w, p, false)?;
                            }
                        }
                    }
                    w.tick();
                }
            }
            for (p, active) in &on {
                let s = w.reg.parse(&format!(
                    "minecraft:observer[facing={},powered={active}]",
                    face[p]
                ))?;
                ensure!(expected.insert(*p, s).is_none(), "drive in swept space");
            }
            if cycle == 0 && i == 0 {
                let raw = flags::CLIENTS
                    | flags::KNOWN_SHAPE
                    | flags::SUPPRESS_DROPS
                    | flags::SKIP_BLOCK_ENTITY_SIDEEFFECTS
                    | flags::SKIP_ON_PLACE;
                for (&q, &s) in &expected {
                    w.set_block(pos(q), s, raw);
                }
                for (&q, &s) in &expected {
                    w.neighbor_changed(pos(q), w.block(s));
                }
                for _ in 0..t.delay {
                    w.tick();
                }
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
            if !diff.is_empty() || pending != 0 {
                return Ok(
                    json!({"status":"mismatch","cycle":cycle+1,"stage":i,"completed":completed,"diff":diff,"pending":pending}),
                );
            }
            if i > 0 {
                completed += 1;
            }
        }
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
