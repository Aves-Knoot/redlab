//! Persistent simulator. Batches contain compact edits, promotions return layouts.
use super::{build, mechanics};
use crate::{MC, load};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    io::{self, BufRead, Write},
    path::Path,
};
use tickwright_engine::{
    Level, Pos, Rules,
    blocks::{self, Kind},
    level::flags,
};
use tickwright_schematic::Schematic;
use tickwright_trace::{BlockState, Transform};

#[derive(Default, Deserialize)]
#[serde(default, deny_unknown_fields)]
struct Gene {
    edits: Vec<(i32, i32, String)>,
    layout: usize,
    route: usize,
    mask: u8,
}
#[derive(Deserialize)]
struct Batch {
    target: String,
    genes: Vec<Gene>,
    #[serde(default)]
    export: bool,
}
#[derive(Debug, Default, Serialize)]
struct Row {
    status: &'static str,
    placed: usize,
    occupied: usize,
    volume: i32,
    open: u32,
    close: u32,
    bounce: u32,
    progress: u32,
    #[serde(skip_serializing_if = "Option::is_none")]
    issue: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    artifact: Option<Value>,
}
struct Pairs {
    height: usize,
    arms: Vec<mechanics::Layout>,
    routes: Vec<build::Route>,
}
impl Pairs {
    fn new(height: usize) -> Self {
        Self {
            height,
            arms: mechanics::enumerate(height)
                .into_iter()
                .filter(|l| l.cycle().is_some())
                .collect(),
            routes: build::routes(),
        }
    }
    fn score(&self, g: &Gene, export: bool) -> Result<Row> {
        ensure!(
            g.edits.is_empty() && g.layout < self.arms.len() && g.route < self.routes.len(),
            "invalid paired gene"
        );
        let l = &self.arms[g.layout];
        let r = self.routes[g.route];
        let (mut s, p) = build::design(l, r, false, 8, 2)?;
        let mut allowed = 0;
        for (side, x) in [0, 5].into_iter().enumerate() {
            for y in 0..self.height {
                let bit = 1 << (side * self.height + y);
                let pos = [x, y as i32, 0];
                if s.block(pos).id == "minecraft:stone" {
                    allowed |= bit;
                    if g.mask & bit != 0 {
                        s.blocks.retain(|(p, _)| *p != pos);
                    }
                }
            }
        }
        let mut row = Row {
            status: "structural",
            occupied: s.blocks.len(),
            placed: s.blocks.len(),
            volume: s.size.iter().product(),
            ..Default::default()
        };
        if g.mask & !allowed != 0 {
            return Ok(row);
        }
        let checked = p.clone().checked(&s)?;
        let f = match checked.prepare(&s) {
            Ok(f) => f,
            Err(e) => {
                row.issue = Some(e.to_string());
                return Ok(row);
            }
        };
        let trial = checked.trial(&f, Transform::IDENTITY)?;
        let trace = crate::simulate(&trial)?;
        let score = trial.score(&trace)?;
        row.progress = (score.matched * 10000 / score.total) as u32;
        if !score.passed() {
            row.status = "invalid";
            row.issue = score.first_failure;
            return Ok(row);
        }
        let s = build::snapshot(&s, &p, &trace)?;
        let mut protocols = vec![];
        for interval in [8, 12] {
            let (_, mut q) = build::design(l, r, false, interval, if export { 12 } else { 2 })?;
            build::require_reset(&mut q, &s);
            let Some(tr) = build::test(&s, &q, export)? else {
                row.status = "reset_or_matrix";
                return Ok(row);
            };
            let t = build::timing(&tr, &q)?;
            row.open = row.open.max(t.open_ticks);
            row.close = row.close.max(t.close_ticks);
            protocols.push(q);
        }
        row.status = "screened";
        if export {
            row.artifact = Some(
                json!({"layout":s.to_fixture("campaign",1)?,"protocols":protocols,"mechanism":l,"route":r,"path":l.cycle()}),
            );
        }
        Ok(row)
    }
}
const RAW: i32 = flags::CLIENTS
    | flags::KNOWN_SHAPE
    | flags::SUPPRESS_DROPS
    | flags::SKIP_BLOCK_ENTITY_SIDEEFFECTS
    | flags::SKIP_ON_PLACE;
fn reference(s: &Schematic, g: &Gene, export: bool) -> Result<Row> {
    let mut cells = s.blocks.clone();
    let mut touched = std::collections::BTreeSet::new();
    for (x, y, state) in &g.edits {
        let p = [*x, *y, 0];
        ensure!(
            (0..s.size[0]).contains(x) && (0..9).contains(y) && touched.insert(p),
            "invalid edit"
        );
        cells.retain(|(pos, _)| *pos != p);
        let state = BlockState::parse(state)?;
        if !state.is_air() {
            cells.push((p, state));
        }
    }
    cells.sort_by_key(|(p, _)| *p);
    let mut w = Level::new(Rules::for_version(MC)?);
    let at = |x: i32, y: i32| Pos::new(x - 2, y - 3, 0);
    let mut initial = vec![];
    let mut lever = None;
    let mut heads = 0;
    for ([x, y, _], block) in &cells {
        let pos = at(*x, *y);
        let state = w.reg.parse(&block.to_string())?;
        ensure!(w.kind(state) != Kind::Other, "unknown component");
        if w.kind(state) == Kind::Lever {
            ensure!(lever.is_none(), "multiple inputs");
            lever = Some(pos);
        }
        if block.id == "minecraft:piston_head" {
            heads += 1;
        }
        w.set_block(pos, state, RAW);
        initial.push((pos, state));
    }
    let lever = lever.ok_or_else(|| anyhow::anyhow!("missing input"))?;
    let mut row = Row {
        status: "setup",
        occupied: cells.len(),
        placed: cells.len() - heads,
        volume: s.size.iter().product(),
        ..Default::default()
    };
    for &(p, st) in &initial {
        if w.kind(st) == Kind::RedstoneWire {
            let u = w.update_from_neighbour_shapes(w.get(p), p);
            w.set_block(p, u, RAW);
        }
    }
    // A raw state paste suppresses normal placement checks. A floating
    // lever can still toggle a door for multiple cycles in this harness.
    if initial
        .iter()
        .any(|&(p, st)| !blocks::placement::state_can_survive(&w, p, st))
    {
        row.status = "support";
        return Ok(row);
    }
    for &(p, _) in &initial {
        w.neighbor_changed(p, w.block(w.get(p)));
    }
    let exact = |w: &Level| {
        w.non_air().count() == initial.len() && initial.iter().all(|&(p, st)| w.get(p) == st)
    };
    let check = |w: &Level| -> Result<()> {
        if let Some(msg) = &w.unsupported {
            anyhow::bail!("{msg}");
        }
        Ok(())
    };
    w.tick();
    check(&w)?;
    if !exact(&w) || !w.pending_block_ticks().is_empty() {
        return Ok(row);
    }
    let material = w.get(at(2, 3));
    let mut door = vec![];
    let mut frame = vec![];
    for x in 1..=5 {
        for y in 2..=6 {
            match ((2..=4).contains(&x), (3..=5).contains(&y)) {
                (true, true) => door.push(at(x, y)),
                (false, false) => (),
                _ => frame.push(at(x, y)),
            }
        }
    }
    if door.iter().any(|&p| w.get(p) != material) || w.is_air(material) {
        return Ok(row);
    }
    row.status = "invalid";
    for edge in 0..if export { 6 } else { 4 } {
        let opening = edge % 2 == 0;
        let input = w.get(lever);
        if w.kind(input) != Kind::Lever || w.flag(input, "powered") != opening {
            return Ok(row);
        }
        blocks::use_without_item(&mut w, lever, input);
        let mut hold = 0;
        let mut best = 0;
        // Fixed intervals in the screen. Finalists use native server idle ticks.
        for t in 1..=48 {
            w.tick();
            check(&w)?;
            if w.non_air().any(|(p, _)| {
                p.z != 0 || !(0..s.size[0]).contains(&(p.x + 2)) || !(0..9).contains(&(p.y + 3))
            }) {
                row.status = "outside";
                return Ok(row);
            }
            let good = door
                .iter()
                .filter(|&&p| {
                    if opening {
                        w.is_air(w.get(p))
                    } else {
                        w.get(p) == material
                    }
                })
                .count() as u32;
            best = best.max(good);
            if good == 9 {
                if hold == 0 {
                    hold = t;
                }
            } else if hold != 0 {
                row.bounce += 1;
                hold = 0;
            }
        }
        row.progress += best;
        if hold == 0 || !w.pending_block_ticks().is_empty() {
            return Ok(row);
        }
        if opening {
            if frame.iter().any(|&p| w.get(p) != material) {
                row.status = "frame";
                return Ok(row);
            }
            row.open = row.open.max(hold);
        } else {
            if !exact(&w) {
                row.status = "reset";
                return Ok(row);
            }
            row.close = row.close.max(hold);
        }
    }
    row.status = "screened";
    if export {
        let s = Schematic::from_blocks(s.size, cells);
        row.artifact =
            Some(json!({"layout":s.to_fixture("campaign",1)?,"lever":[lever.x+2,lever.y+3,0]}));
    }
    Ok(row)
}
pub fn serve() -> Result<()> {
    let pairs = [Pairs::new(2), Pairs::new(3), Pairs::new(4)];
    let controls = ["56", "63"]
        .map(|id| {
            load(Path::new(&format!(
                "records/redstonepedia/{id}/layout.json"
            )))
        })
        .into_iter()
        .collect::<Result<Vec<_>>>()?;
    let mut out = io::stdout().lock();
    writeln!(
        out,
        "{}",
        json!({"grammar":1,"minecraft":MC,"pairs":pairs.iter().map(|p|p.arms.iter().map(|l|l.arms.iter().map(|a|a.actuators).collect::<Vec<_>>()).collect::<Vec<_>>()).collect::<Vec<_>>(),"routes":pairs[0].routes.len()})
    )?;
    out.flush()?;
    for line in io::stdin().lock().lines() {
        let b: Batch = serde_json::from_str(&line?)?;
        ensure!(b.genes.len() <= 1024, "batch too large");
        let mut rows = vec![];
        for g in b.genes {
            let scored = match b.target.as_str() {
                "rp56" => reference(&controls[0], &g, b.export),
                "rp63" => reference(&controls[1], &g, b.export),
                "2x2" => pairs[0].score(&g, b.export),
                "2x3" => pairs[1].score(&g, b.export),
                "2x4" => pairs[2].score(&g, b.export),
                _ => anyhow::bail!("unknown campaign target"),
            };
            rows.push(scored.unwrap_or_else(|e| Row {
                status: "unsupported",
                issue: Some(format!("{e:#}")),
                ..Default::default()
            }));
        }
        serde_json::to_writer(&mut out, &rows)?;
        writeln!(out)?;
        out.flush()?;
    }
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn a_floating_lever_is_rejected_before_cycle_scoring() -> Result<()> {
        let f = load(Path::new("records/redstonepedia/63/layout.json"))?;
        for mount in ["face=ceiling,facing=west", "face=wall,facing=west"] {
            let g = Gene {
                edits: vec![
                    (7, 8, "minecraft:air".into()),
                    (6, 8, format!("minecraft:lever[{mount},powered=true]")),
                ],
                ..Default::default()
            };
            assert_eq!(reference(&f, &g, true)?.status, "support");
        }
        Ok(())
    }
    #[test]
    fn stable_timings_agree_with_captures() -> Result<()> {
        for (id, expect) in [("56", (36, 19)), ("63", (15, 15))] {
            let f = load(Path::new(&format!(
                "records/redstonepedia/{id}/layout.json"
            )))?;
            let row = reference(&f, &Gene::default(), true)?;
            assert_eq!(row.status, "screened", "{id}: {row:?}");
            assert_eq!((row.open, row.close), expect);
        }
        Ok(())
    }
}
