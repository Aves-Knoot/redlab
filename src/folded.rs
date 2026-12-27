//! Fold the generated plain 3×3 door around the same two independent loads.
//! Each candidate still has seven sticky pistons and a full open stone frame.
use crate::{
    MC,
    protocol::{Pos, Protocol},
    simulate, write_json,
};
use anyhow::{Context, Result, ensure};
use serde::Serialize;
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::Path,
    time::Instant,
};
use tickwright_schematic::{Format, Schematic};
use tickwright_trace::{BlockState, FixtureSource, Kind, Trace, Transform};

const WARM: u32 = 440;
const WIRE: &str = "redstone_wire[power=0]";
const INERT: &str = "obsidian";
const LEVER: &str = "lever[face=floor,facing=north,powered=false]";
const DOWN: &str = "sticky_piston[extended=false,facing=down]";
const STONE: &str = "stone";
const LAMP: &str = "redstone_lamp[lit=false]";

#[derive(Clone, Copy, Debug, Serialize, PartialEq, Eq, PartialOrd, Ord)]
enum Fold {
    // Remove the rightmost descent. Either retain the old left dust stub
    // or place the last wire under the observer.
    Narrow {
        under: bool,
    },
    // Turn both upper timers outward. Route the lower power on either side.
    Shallow {
        right: bool,
        return_tap: bool,
        corner: bool,
    },
}
impl Fold {
    fn dimensions(self) -> Pos {
        match self {
            Self::Narrow { .. } => [6, 9, 4],
            Self::Shallow { .. } => [7, 9, 3],
        }
    }
}
#[derive(Clone, Copy, Debug, Serialize, PartialEq, Eq, PartialOrd, Ord)]
struct Route {
    fold: Fold,
    left: u8,
    right: u8,
}
fn candidates() -> Vec<Route> {
    let mut all = Vec::new();
    for left in 1..=4 {
        for right in 1..=4 {
            let mut add = |fold| all.push(Route { fold, left, right });
            for b in [false, true] {
                add(Fold::Narrow { under: b });
                for return_tap in [false, true] {
                    for corner in [false, true] {
                        add(Fold::Shallow {
                            right: b,
                            return_tap,
                            corner,
                        });
                    }
                }
            }
        }
    }
    all
}

fn seed() -> Result<Schematic> {
    let source = FixtureSource::from_json(include_str!("../discoveries/plain-3x3/layout.json"))?;
    Schematic::from_fixture(&source.resolve(Transform::IDENTITY)?)
}

#[derive(Default)]
struct Grid(BTreeMap<Pos, BlockState>);
impl Grid {
    fn put(&mut self, q: Pos, b: &str) -> Result<()> {
        let state = BlockState::parse(b)?;
        if let Some(previous) = self.0.insert(q, state.clone()) {
            ensure!(previous == state, "overlap at {q:?}");
        }
        Ok(())
    }
    fn wire(&mut self, x: i32, y: i32, z: i32, support: &str) -> Result<()> {
        self.put([x, y - 1, z], support)?;
        self.put([x, y, z], WIRE)
    }
    fn base(s: &Schematic, depth: i32) -> Result<Self> {
        let mut g = Self::default();
        for (q, b) in &s.blocks {
            let [x, y, z] = *q;
            let center = (2..=4).contains(&x);
            let frame = (2..=4).contains(&y) && z == 3 && matches!(x, 1 | 5);
            if frame || (center && z >= 2 && matches!(y, 0 | 1 | 5 | 6)) {
                let q = [x, y, z + depth - 4];
                if b.id == "minecraft:redstone_wire" {
                    g.put(q, WIRE)?;
                } else {
                    g.put(q, &b.to_string())?;
                }
            }
        }
        Ok(g)
    }
    fn arm(&mut self, x: i32, z: i32, dx: i32, dz: i32, delay: u8) -> Result<()> {
        let face = match (dx, dz) {
            (0, -1) => "north",
            (-1, 0) => "west",
            (1, 0) => "east",
            _ => anyhow::bail!("invalid arm"),
        };
        for y in 7..=8 {
            self.put([x, y, z], DOWN)?;
        }
        self.put(
            [x + dx, 7, z + dz],
            &format!("observer[facing={face},powered=false]"),
        )?;
        self.put(
            [x + dx, 8, z + dz],
            &format!("repeater[delay={delay},facing={face},locked=false,powered=false]"),
        )?;
        self.wire(x + 2 * dx, 8, z + 2 * dz, LAMP)
    }
}

fn layout(s: &Schematic, r: Route) -> Result<Schematic> {
    let size = r.fold.dimensions();
    let mut g = Grid::base(s, size[2])?;
    match r.fold {
        Fold::Narrow { under } => {
            g.arm(2, 2, 0, -1, r.left)?;
            g.arm(4, 2, 0, -1, r.right)?;
            for x in 0..=5 {
                if !matches!(x, 2 | 4) {
                    g.wire(x, 8, 0, STONE)?;
                }
                if x != 0 {
                    g.wire(x, 6, 0, INERT)?;
                }
            }
            for x in [0, 5] {
                g.wire(x, 8, 1, STONE)?;
            }
            g.wire(0, 8, 2, STONE)?;
            g.put([1, 7, 2], STONE)?;
            g.put(
                [1, 8, 2],
                "repeater[delay=2,facing=west,locked=false,powered=false]",
            )?;
            g.put([5, 7, 2], STONE)?;
            g.put([5, 8, 2], LEVER)?;
            for z in [1, 2] {
                g.wire(5, 6, z, INERT)?;
            }
            if under {
                g.wire(2, 6, 1, INERT)?;
            } else {
                for (x, z) in [(0, 2), (1, 2), (1, 1)] {
                    g.wire(x, 6, z, INERT)?;
                }
            }
            for (y, z) in [(5, 0), (4, 1), (3, 2)] {
                g.wire(0, y, z, STONE)?;
            }
            g.wire(1, 2, 2, INERT)?;
        }
        Fold::Shallow {
            right,
            return_tap,
            corner,
        } => {
            g.arm(2, 1, -1, 0, r.left)?;
            g.arm(4, 1, 1, 0, r.right)?;
            for x in 0..=6 {
                g.wire(x, 8, 2, STONE)?;
            }
            g.put([3, 7, 1], INERT)?;
            g.put([3, 8, 1], LEVER)?;
            g.wire(3, 7, 0, INERT)?;
            let side = |x| if right { 6 - x } else { x };
            for (x, z) in [(0, 1), (1, 1), (1, 0), (2, 0)] {
                g.wire(side(x), 6, z, INERT)?;
            }
            if corner {
                g.wire(side(0), 6, 0, INERT)?;
            }
            if return_tap {
                g.wire(side(4), 6, 0, INERT)?;
            }
            // The first step runs directly over a visible stone jamb.
            for (x, y, z) in [(1, 5, 2), (0, 4, 2), (0, 3, 1), (1, 2, 1)] {
                g.wire(side(x), y, z, STONE)?;
            }
        }
    }
    Ok(Schematic::from_blocks(size, g.0))
}

fn protocol(s: &Schematic, interval: u32, cycles: u32) -> Result<Protocol> {
    let input = s
        .blocks
        .iter()
        .find(|(_, b)| b.id == "minecraft:lever")
        .context("missing lever")?
        .0;
    let [w, h, d] = s.size;
    let mut p = Protocol {
        name: format!("folded_{interval}"),
        warmup: WARM,
        construct: true,
        scaffold: true,
        inputs: vec![input],
        interval,
        cycles,
        on: vec![],
        off: vec![],
        before: vec![],
        steps: vec![],
    };
    for t in interval - 1..=interval {
        for x in 2..=4 {
            for y in 2..=4 {
                p.on.push((t, [x, y, d - 1], STONE.into()));
            }
        }
    }
    p.on.push((interval, input, "lever[powered=true]".into()));
    for y in 0..h {
        for z in 0..d {
            for x in 0..w {
                let q = [x, y, z];
                p.off.push((interval, q, s.block(q).to_string()));
            }
        }
    }
    Ok(p)
}

fn screen(s: &Schematic) -> Result<(crate::protocol::Score, Trace)> {
    let p = protocol(s, 20, 2)?.checked(s)?;
    let test = p.trial(&p.prepare(s)?, Transform::IDENTITY)?;
    let tr = simulate(&test)?;
    Ok((test.score(&tr)?, tr))
}
fn exact(mut s: Schematic, tr: &Trace) -> Result<Schematic> {
    for (q, b) in &mut s.blocks {
        if b.id != "minecraft:redstone_wire" {
            continue;
        }
        let [x, y, z] = *q;
        let v = tr
            .entries
            .iter()
            .rev()
            .find(|e| e.kind == Kind::Set && e.tick <= WARM && e.pos == [x, y + 1, z])
            .and_then(|e| e.state.as_deref())
            .context("missing wire")?;
        *b = BlockState::parse(v)?;
        ensure!(
            b.id == "minecraft:redstone_wire" && b.get("power") == Some("0"),
            "wire failed to settle"
        );
    }
    Ok(s)
}

// The fixed protocol tests the face and complete reset. Independently replay
// all writes to check the open surround, approach, backing and stable times.
fn audit(s: &Schematic, tr: &Trace, t: Transform, interval: u32) -> Result<Value> {
    let [w, h, d] = s.size;
    let point = |x, y, z| t.pos([x, y + 1, z], [w, h + 1, d]);
    let mut face = vec![];
    let mut approach = vec![];
    let mut frame = vec![];
    let mut backing = BTreeMap::new();
    for x in 2..=4 {
        for y in 2..=4 {
            face.push(point(x, y, d - 1));
            for z in 0..d - 1 {
                approach.push(point(x, y, z));
            }
            if y > 2 {
                backing.insert(
                    point(x, y, d - 2),
                    if x == 2 {
                        "minecraft:honey_block"
                    } else {
                        "minecraft:slime_block"
                    },
                );
            }
        }
        for y in [1, 5] {
            frame.push(point(x, y, d - 1));
        }
        for edge in [1, 5] {
            frame.push(point(edge, x, d - 1));
        }
    }
    let mut states: BTreeMap<Pos, &str> = tr
        .initial
        .iter()
        .filter(|(_, _, _, v)| v != "minecraft:air")
        .map(|(x, y, z, b)| ([*x, *y, *z], b.as_str()))
        .collect();
    let mut writes = tr.entries.iter().filter(|e| e.kind == Kind::Set).peekable();
    let mut initial = BTreeMap::new();
    let mut closed = None;
    let mut swept = BTreeSet::new();
    let mut last = [0; 5];
    let mut worst = [0; 5];
    for tick in 0..=tr.ticks {
        while writes.peek().is_some_and(|e| e.tick <= tick) {
            let e = writes.next().unwrap();
            let state = e.state.as_deref().context("missing write")?;
            if state == "minecraft:air" {
                states.remove(&e.pos);
            } else {
                states.insert(e.pos, state);
                if tick > WARM {
                    swept.insert(e.pos);
                }
            }
        }
        if tick == WARM {
            initial = states.clone();
            swept.extend(initial.keys().copied());
            ensure!(
                initial.len() == s.blocks.len(),
                "unexpected initial occupancy"
            );
        }
        if tick <= WARM {
            continue;
        }
        let elapsed = tick - WARM - 1;
        let delay = elapsed % interval + 1;
        if delay == 1 {
            last = [0; 5];
        }
        let opening = (elapsed / interval) % 2 == 1;
        let stone = |q: &Pos| states.get(q) == Some(&"minecraft:stone");
        let air = |q: &Pos| !states.contains_key(q);
        let checks = [
            opening || face.iter().all(stone),
            !opening || face.iter().all(air),
            !opening || approach.iter().all(air),
            !opening || frame.iter().all(stone),
            !opening || states == initial,
        ];
        for (i, ok) in checks.iter().enumerate() {
            if !ok {
                last[i] = delay;
            }
        }
        if delay == interval {
            ensure!(
                checks.iter().all(|ok| *ok),
                "geometry or reset failed at {tick}"
            );
            if !opening {
                ensure!(
                    approach.iter().all(|q| states.get(q) == backing.get(q)),
                    "unexpected closed backing"
                );
                ensure!(
                    closed.get_or_insert_with(|| states.clone()) == &states,
                    "closed state changed"
                );
            }
            for i in 0..5 {
                worst[i] = worst[i].max(last[i] + 1);
            }
        }
    }
    Ok(
        json!({"ticks":worst,"swept_cells":swept.len(),"closed":closed.context("no closure")?.len()}),
    )
}

fn matrix(s: &Schematic) -> Result<Vec<Value>> {
    let mut rows = vec![];
    for interval in [20, 28] {
        let p = protocol(s, interval, 12)?.checked(s)?;
        let mut f = p.prepare(s)?;
        for (i, origin) in [[0, 100, 0], [15, 100, -1]].into_iter().enumerate() {
            f.origin = Some(origin);
            f.name = format!("{}_{}", p.name, i);
            for t in Transform::all() {
                let test = p.trial(&f, t)?;
                let tr = simulate(&test)?;
                let score = test.score(&tr)?;
                ensure!(score.passed(), "{} {score:?}", test.fixture.id);
                let data = audit(s, &tr, t, interval).with_context(|| test.fixture.id.clone())?;
                rows.push(
                    json!({"trial":test.fixture.id,"origin":origin,"score":score,"audit":data}),
                );
            }
        }
    }
    Ok(rows)
}

fn export(out: &Path, s: &Schematic) -> Result<()> {
    fs::create_dir(out)?;
    let f = s.to_fixture("folded", 1)?;
    write_json(out.join("layout.json"), &f)?;
    write_json(
        out.join("materials.json"),
        &tickwright_materials::Table::for_version(MC)?
            .list_fixture(&f.resolve(Transform::IDENTITY)?)?,
    )?;
    for interval in [20, 28] {
        write_json(
            out.join(format!("interval-{interval}.json")),
            &protocol(s, interval, 12)?,
        )?;
    }
    for (suffix, fmt) in [
        ("schem", Format::Sponge),
        ("litematic", Format::Litematic),
        ("nbt", Format::Structure),
    ] {
        let bytes = s.write(fmt);
        let rt = Schematic::read(&bytes)?;
        ensure!(
            s.size == rt.size && s.blocks == rt.blocks,
            "format round trip failed"
        );
        fs::write(out.join(format!("build.{suffix}")), bytes)?;
    }
    Ok(())
}

pub fn run(out: &Path) -> Result<()> {
    ensure!(!out.exists(), "choose a new directory");
    fs::create_dir_all(out)?;
    let start = Instant::now();
    let source = seed()?;
    let mut rows = vec![];
    let mut passing = vec![];
    let mut unsupported = 0;
    for r in candidates() {
        let s = layout(&source, r)?;
        let volume = s.size.iter().product::<i32>();
        let mut row = json!({"route":r,"occupied":s.blocks.len(),"volume":volume});
        match screen(&s) {
            Ok((score, tr)) => {
                if score.passed() {
                    let data = audit(&s, &tr, Transform::IDENTITY, 20)?;
                    let total =
                        data["ticks"][0].as_u64().unwrap() + data["ticks"][4].as_u64().unwrap();
                    row["audit"] = data;
                    passing.push((volume, s.blocks.len(), total, r));
                }
                row["score"] = json!(score);
            }
            Err(e) => {
                unsupported += 1;
                row["error"] = json!(format!("{e:#}"));
            }
        }
        rows.push(row);
    }
    write_json(out.join("screen.json"), &rows)?;
    let mut summary = json!({"status":"simulation_only","minecraft":MC,"generated":rows.len(),"passed":passing.len(),
        "unsupported":unsupported,"screen_seconds":start.elapsed().as_secs_f64(),"matrix_pass":false});
    passing.sort();
    let mut rejected = vec![];
    let mut winners = BTreeSet::new();
    for (volume, occupied, _, r) in passing {
        let family = match r.fold {
            Fold::Shallow { .. } => "shallow",
            Fold::Narrow { .. } => "narrow",
        };
        if winners.contains(family) {
            continue;
        }
        let s = layout(&source, r)?;
        let (score, tr) = screen(&s)?;
        ensure!(score.passed(), "nonrepeatable screen");
        let s = exact(s, &tr)?;
        match matrix(&s) {
            Ok(matrix) => {
                let best = out.join(family);
                export(&best, &s)?;
                write_json(best.join("matrix.json"), &matrix)?;
                winners.insert(family);
                summary[family] = json!({"route":r,"size":s.size,"volume":volume,"occupied":occupied,"identity":matrix[0]["audit"]});
            }
            Err(e) => rejected.push(json!({"route":r,"error":format!("{e:#}")})),
        }
    }
    write_json(out.join("rejected.json"), &rejected)?;
    summary["matrix_pass"] = json!(winners.len() == 2);
    summary["matrix_rejected"] = json!(rejected.len());
    write_json(out.join("summary.json"), &summary)?;
    println!("{summary}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn keeps_every_open_stone_and_empty_approach() -> Result<()> {
        let source = seed()?;
        let mut keys = BTreeSet::new();
        for r in candidates() {
            let s = layout(&source, r)?;
            ensure!(
                keys.insert(
                    s.blocks
                        .iter()
                        .map(|(q, b)| (*q, b.to_string()))
                        .collect::<Vec<_>>()
                ),
                "duplicate"
            );
            let d = s.size[2];
            for x in 2..=4 {
                for y in 2..=4 {
                    for z in 0..d {
                        assert!(s.block([x, y, z]).is_air());
                    }
                }
                for q in [[1, x, d - 1], [5, x, d - 1], [x, 1, d - 1], [x, 5, d - 1]] {
                    assert_eq!(s.block(q).id, "minecraft:stone");
                }
            }
        }
        assert_eq!(keys.len(), 160);
        Ok(())
    }

    #[test]
    fn missing_return_tap_breaks_reset() -> Result<()> {
        for return_tap in [false, true] {
            let r = Route {
                fold: Fold::Shallow {
                    right: false,
                    return_tap,
                    corner: false,
                },
                left: 2,
                right: 2,
            };
            let s = layout(&seed()?, r)?;
            let (score, tr) = screen(&s)?;
            assert_eq!(score.passed(), return_tap, "{score:?}");
            if return_tap {
                assert_eq!(s.blocks.len(), 77);
                let exact = exact(s, &tr)?;
                let (score, tr) = screen(&exact)?;
                assert!(score.passed());
                audit(&exact, &tr, Transform::IDENTITY, 20)?;
            } else {
                assert!(score.first_failure.unwrap().contains("tick 480"));
            }
        }
        Ok(())
    }
}
