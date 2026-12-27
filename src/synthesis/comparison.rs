//! Paired 2×3 pilot. The source score is a search signal, never a verdict.
//! See docs/PAIRED_COMPARISON.md for the upstream credit and adapters.
use super::{
    build::{self, Route},
    mechanics::{self, Arm, Layout},
};
use crate::{
    MC,
    protocol::{Pos, Protocol, Score},
    simulate, write_json,
};
use anyhow::{Context, Result, ensure};
use serde_json::json;
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::Path,
    time::Instant,
};
use tickwright_schematic::Schematic;
use tickwright_trace::{BlockState, Kind, Trace, Transform};

const SOURCE: &str = "f0d66354d89517cd032a2ed75afb1a5ff957af24";
const BUDGET: usize = 128;
const INTERVAL: u32 = 8;
type Key = [usize; 3]; // left arm, right arm, common route

struct Space {
    arms: Vec<Arm>,
    routes: Vec<Route>,
    mechanical: Vec<Key>,
}
impl Space {
    fn new() -> Self {
        let layouts = mechanics::enumerate(3);
        let arms: Vec<_> = layouts
            .iter()
            .map(|l| l.arms[0].clone())
            .collect::<BTreeSet<_>>()
            .into_iter()
            .collect();
        let routes: Vec<_> = build::routes()
            .into_iter()
            .filter(|r| r.delay.is_none())
            .collect();
        let mut mechanical = Vec::new();
        for r in 0..routes.len() {
            for layout in &layouts {
                if layout.cycle().is_some() {
                    let [a, b] = layout
                        .arms
                        .each_ref()
                        .map(|arm| arms.binary_search(arm).unwrap());
                    mechanical.push([a, b, r]);
                }
            }
        }
        Self {
            arms,
            routes,
            mechanical,
        }
    }
    fn design(
        &self,
        [a, b, r]: Key,
        side: Option<usize>,
        interval: u32,
        cycles: u32,
    ) -> Result<(Schematic, Protocol)> {
        let layout = Layout {
            arms: [self.arms[a].clone(), self.arms[b].clone()],
        };
        let (mut s, mut p) = build::design(&layout, self.routes[r], true, interval, cycles)?;
        if let Some(i) = side {
            // Remove the opposite payload and replace its actuators with inert
            // roof supports. Keep every wire and the same shared input.
            let (post, load) = if i == 0 { (5, 4) } else { (0, 1) };
            s.blocks
                .retain(|([x, y, _], _)| *x != load || !(1..=3).contains(y));
            for ([x, y, _], b) in &mut s.blocks {
                if *x == post && (1..=3).contains(y) {
                    *b = BlockState::parse("stone")?;
                }
            }
            for v in [&mut p.on, &mut p.off, &mut p.before] {
                v.retain(|(_, pos, _)| (pos[0] < 3) == (i == 0));
            }
        }
        Ok((s, p))
    }

    fn observe(&self, k: Key, side: Option<usize>, interval: u32, cycles: u32) -> Result<Observed> {
        let (s, mut p) = self.design(k, side, interval, cycles)?;
        let f = p.prepare(&s)?;
        let tr = simulate(&p.trial(&f, Transform::IDENTITY)?)?;
        let placed = build::snapshot(&s, &p, &tr)?;
        // Only the originally unspecified dust connections can be learned.
        // All original properties and the full open state remain mandatory.
        for (pos, state) in &s.blocks {
            let got = placed.block(*pos);
            ensure!(
                state.props.iter().all(|(k, v)| got.props.get(k) == Some(v)),
                "placement mismatch at {pos:?}"
            );
        }
        build::require_reset(&mut p, &placed);
        let score = p
            .clone()
            .checked(&placed)?
            .trial(&f, Transform::IDENTITY)?
            .score(&tr)?;
        Ok(Observed {
            s: placed,
            p,
            tr,
            score,
        })
    }
}
struct Observed {
    s: Schematic,
    p: Protocol,
    tr: Trace,
    score: Score,
}

fn snapshot(tr: &Trace, until: u32) -> BTreeMap<Pos, &str> {
    let mut state: BTreeMap<_, _> = tr
        .initial
        .iter()
        .map(|(x, y, z, b)| ([*x, *y, *z], b.as_str()))
        .collect();
    for e in &tr.entries {
        if e.tick > until {
            break;
        }
        if e.kind == Kind::Set
            && let Some(b) = e.state.as_deref()
        {
            state.insert(e.pos, b);
        }
    }
    state
}

// Independent implementation of Jogobeny's two-snapshot rule. Each row
// contributes 5/30 for stone and another 5/30 for clearing that stone.
// An alternate nonair block earns only 3/30, irrespective of clearing.
fn points(on: &str, off: &str, adapt: bool) -> u8 {
    if on.contains("minecraft:stone") || (adapt && on == "minecraft:smooth_stone") {
        5 + 5 * u8::from(off.contains("minecraft:air"))
    } else if on.contains("minecraft:air") {
        0
    } else {
        3
    }
}
fn reward(alive: bool, best: u8, occupied: usize, capacity: usize) -> f64 {
    if !alive {
        0.0
    } else if best == 30 {
        1.0 + 0.05 * (1.0 - occupied as f64 / capacity as f64)
    } else {
        f64::from(best) / 30.0
    }
}

#[derive(Clone, Copy, Debug, serde::Serialize, Default)]
struct Half {
    literal: f64,
    adapted: f64,
    column: bool,
    passed: bool,
    swept: Pos,
}

fn partial(o: &Observed, side: usize) -> Half {
    let on = snapshot(&o.tr, o.p.warmup + o.p.interval);
    let off = snapshot(&o.tr, o.p.warmup + 2 * o.p.interval);
    let active = on
        .get(&o.p.inputs[0])
        .is_some_and(|b| b.starts_with("minecraft:lever[") && b.contains("powered=true"));
    let left = if side == 0 { 0 } else { 4 };
    let mut max = [0; 2];
    let mut column = false;
    for x in left - 1..=left + 2 {
        for z in -1..=1 {
            if (left..left + 2).contains(&x) && z == 0 {
                continue;
            }
            let mut score = [0; 2];
            let mut expected = 0;
            for y in 1..=3 {
                let pos = [x, y, z];
                let a = *on.get(&pos).unwrap_or(&"minecraft:air");
                let b = *off.get(&pos).unwrap_or(&"minecraft:air");
                score[0] += points(a, b, false);
                score[1] += points(a, b, true);
                let rest = if side == 0 { 1 } else { 4 };
                expected += usize::from(a == o.s.block([rest, y, 0]).id && b == "minecraft:air");
            }
            for i in 0..2 {
                max[i] = max[i].max(score[i]);
            }
            if pos_is_aperture(x, z, side) && expected == 3 {
                column = true;
            }
        }
    }
    let [literal, adapted] = max.map(|n| reward(active, n, o.s.blocks.len(), 36));
    Half {
        literal,
        adapted,
        column: column && active,
        swept: swept(&o.tr),
        passed: o.score.passed() && swept(&o.tr) == o.s.size,
    }
}
fn pos_is_aperture(x: i32, z: i32, side: usize) -> bool {
    z == 0 && x == 2 + side as i32
}

#[derive(Default, Clone, Copy, serde::Serialize)]
struct Row {
    pass: bool,
    high: bool,
    literal: f64,
    fitness: f64,
    behavior: [u32; 5],
    blocks: usize,
    swept: Pos,
    close: u32,
    open: u32,
}
struct Data {
    rows: BTreeMap<Key, Row>,
    halves: BTreeMap<Key, Half>,
    errors: Vec<serde_json::Value>,
}
fn sweep(space: &Space) -> Result<Data> {
    let mut rows = BTreeMap::new();
    let mut halves = BTreeMap::new();
    let mut errors = vec![];
    for r in 0..space.routes.len() {
        for a in 0..space.arms.len() {
            for side in 0..2 {
                let key = [a, side, r];
                match space.observe([a, a, r], Some(side), INTERVAL, 2) {
                    Ok(o) => {
                        halves.insert(key, partial(&o, side));
                    }
                    Err(e) => {
                        errors.push(json!({"isolated":key,"error":format!("{e:#}")}));
                    }
                }
            }
        }
        for a in 0..space.arms.len() {
            for b in 0..space.arms.len() {
                let k = [a, b, r];
                let mut row = Row::default();
                if let (Some(l), Some(h)) = (halves.get(&[a, 0, r]), halves.get(&[b, 1, r])) {
                    row.high = l.column && h.column && l.passed && h.passed;
                    row.literal = l.literal + h.literal;
                    row.fitness = l.adapted + h.adapted;
                }
                match space.observe(k, None, INTERVAL, 2) {
                    Ok(o) => {
                        row.behavior = behavior(&o);
                        row.swept = swept(&o.tr);
                        row.pass = o.score.passed() && row.swept == o.s.size;
                        row.blocks = o.s.blocks.len();
                        if row.pass {
                            let t = build::timing(&o.tr, &o.p)?;
                            row.close = t.close_ticks;
                            row.open = t.open_ticks;
                        }
                    }
                    Err(e) => errors.push(json!({"pair":k,"error":format!("{e:#}")})),
                }
                rows.insert(k, row);
            }
        }
    }
    Ok(Data {
        rows,
        halves,
        errors,
    })
}

// First-cycle descriptor for the optional behavior archive. A bit is set
// for a nonair cell, bottom to top in the left then the right column.
fn behavior(o: &Observed) -> [u32; 5] {
    let mut result = [0; 5];
    for step in 0..2 {
        let start = o.p.warmup + step * o.p.interval;
        let state = snapshot(&o.tr, start + o.p.interval);
        let mut mask = 0;
        for x in 2..=3 {
            for y in 1..=3 {
                if state.get(&[x, y, 0]).is_some_and(|b| *b != "minecraft:air") {
                    mask |= 1 << ((x - 2) * 3 + y - 1);
                }
            }
        }
        result[step as usize] = mask;
        result[2 + step as usize] =
            o.tr.entries
                .iter()
                .filter(|e| {
                    e.kind == Kind::Set
                        && e.tick > start
                        && e.tick <= start + o.p.interval
                        && (2..=3).contains(&e.pos[0])
                        && (1..=3).contains(&e.pos[1])
                        && e.pos[2] == 0
                })
                .map(|e| e.tick - start)
                .max()
                .unwrap_or(0);
        if step == 1 {
            result[4] = u32::from(
                o.p.off
                    .iter()
                    .filter(|c| c.0 == o.p.interval)
                    .rev()
                    .take(36)
                    .all(|(_, pos, b)| *state.get(pos).unwrap_or(&"minecraft:air") == b),
            );
        }
    }
    result
}

struct Rng(u64);
impl Rng {
    fn pick(&mut self, n: usize) -> usize {
        self.0 = self
            .0
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        (((self.0 >> 32) * n as u64) >> 32) as usize
    }
    fn mutate(&mut self, mut k: Key, sizes: Key) -> Key {
        let i = self.pick(3);
        k[i] = (k[i] + 1 + self.pick(sizes[i] - 1)) % sizes[i];
        k
    }
}

#[derive(Clone, Copy, PartialEq, serde::Serialize)]
enum Method {
    Random,
    Local,
    Crossover,
    LiteralCrossover,
    Mechanical,
    Archive,
}

fn replay(space: &Space, data: &Data, method: Method, seed: u64) -> serde_json::Value {
    let start = Instant::now();
    let mut rng = Rng(seed);
    let sizes = [space.arms.len(), space.arms.len(), space.routes.len()];
    let fitness = |k: &Key| {
        if method == Method::LiteralCrossover {
            data.rows[k].literal
        } else {
            data.rows[k].fitness
        }
    };
    let mut visited = BTreeSet::new();
    let mut halves = BTreeSet::new();
    let mut order: Vec<Key> = Vec::new();
    let mut best: Vec<Key> = Vec::new();
    let mut archive = BTreeMap::new();
    let mut hits = 0;
    let mut high = 0;
    let mut first = None;
    let mut rejected = 0;
    let mut attempts = 0;
    while order.len() < BUDGET {
        let n = order.len();
        let k = if method == Method::Mechanical {
            space.mechanical[n]
        } else if attempts >= 16
            || n.is_multiple_of(16)
            || method == Method::Random
            || (matches!(method, Method::LiteralCrossover | Method::Crossover) && n < 8)
        {
            sizes.map(|size| rng.pick(size))
        } else if method == Method::Local {
            rng.mutate(best[0], sizes)
        } else if method == Method::Archive {
            let parent = *archive.values().nth(rng.pick(archive.len())).unwrap();
            rng.mutate(parent, sizes)
        } else {
            let i = rng.pick(best.len());
            let j = (i + 1 + rng.pick(best.len() - 1)) % best.len();
            let mut child = best[i];
            let cut = 1 + rng.pick(2);
            child[cut..].copy_from_slice(&best[j][cut..]);
            if rng.pick(2) == 0 {
                rng.mutate(child, sizes)
            } else {
                child
            }
        };
        if !visited.insert(k) {
            rejected += 1;
            attempts += 1;
            continue;
        }
        attempts = 0;
        let [a, b, r] = k;
        halves.extend([[a, 0, r], [b, 1, r]]);
        order.push(k);
        let row = data.rows[&k];
        high += usize::from(row.high);
        if row.pass {
            hits += 1;
            first.get_or_insert(n + 1);
        }
        best.push(k);
        best.sort_by(|i, j| fitness(j).total_cmp(&fitness(i)));
        best.truncate(8);
        let elite = archive.entry(row.behavior).or_insert(k);
        if fitness(&k) > fitness(elite) {
            *elite = k;
        }
    }
    json!({"method":method,"seed":seed,"unique":visited.len(),"duplicates":rejected,"proposals":visited.len()+rejected,
        "unique_isolated":halves.len(),"high":high,"passes":hits,"first_pass":first,
        "signatures":archive.len(),"repeat_signatures":visited.len()-archive.len(),
        "replay_us":start.elapsed().as_micros(),"order":order})
}

fn group(data: &Data, mirrored: Option<bool>) -> serde_json::Value {
    let rows: Vec<_> = data
        .rows
        .iter()
        .filter(|(k, _)| mirrored.is_none_or(|m| m == (k[0] == k[1])))
        .collect();
    let mut surviving = BTreeSet::new();
    let mut eligible = BTreeSet::new();
    let mut high = 0;
    let mut retained = 0;
    for &(&[a, b, r], row) in &rows {
        if row.high {
            high += 1;
            eligible.extend([[a, 0, r], [b, 1, r]]);
            if row.pass {
                retained += 1;
                surviving.extend([[a, 0, r], [b, 1, r]]);
            }
        }
    }
    let peak = rows.iter().map(|(_, row)| row.fitness).fold(0., f64::max);
    let raw_peak = rows.iter().map(|(_, row)| row.literal).fold(0., f64::max);
    json!({"total":rows.len(),"passing":rows.iter().filter(|(_,r)|r.pass).count(),
        "both_high":high,"both_high_passing":retained,"eligible_halves":eligible.len(),
        "surviving_halves":surviving.len(),"max_adapted":peak,"max_literal":raw_peak,
        "at_max_adapted":rows.iter().filter(|(_,r)|r.fitness==peak).count(),
        "at_max_literal":rows.iter().filter(|(_,r)|r.literal==raw_peak).count()})
}

fn swept(tr: &Trace) -> [i32; 3] {
    let mut min = [i32::MAX; 3];
    let mut max = [i32::MIN; 3];
    let mut add = |p: Pos| {
        for i in 0..3 {
            min[i] = min[i].min(p[i]);
            max[i] = max[i].max(p[i]);
        }
    };
    for &(x, y, z, ref b) in &tr.initial {
        if b != "minecraft:air" {
            add([x, y, z]);
        }
    }
    for e in &tr.entries {
        if e.kind == Kind::Set && e.state.as_deref().is_some_and(|b| b != "minecraft:air") {
            add(e.pos);
        }
    }
    std::array::from_fn(|i| max[i] - min[i] + 1)
}

fn witness(space: &Space, data: &Data, out: &Path) -> Result<serde_json::Value> {
    use mechanics::Tile::*;
    let arm = |middle| {
        space
            .arms
            .iter()
            .position(|a| a.actuators == 2 && a.payload == [Stone, middle, Stone])
            .context("missing central piston")
    };
    let i = arm(Slime)?;
    let h = arm(Honey)?;
    let r = space
        .routes
        .iter()
        .position(|r| r.lever == 2 && r.drop_left && r.drop_right)
        .context("missing direct route")?;
    let pair = [i, i, r];
    let mismatch = data
        .rows
        .values()
        .filter(|row| row.high && !row.pass)
        .map(|row| row.blocks)
        .min();
    ensure!(
        data.rows[&pair].high
            && !data.rows[&pair].pass
            && mismatch == Some(data.rows[&pair].blocks),
        "mismatch changed"
    );
    let mut records = vec![];
    let mut totals = vec![];
    for (name, k, side) in [
        ("left", pair, Some(0)),
        ("right", pair, Some(1)),
        ("joined", pair, None),
        ("repair", [i, h, r], None),
    ] {
        for interval in [INTERVAL, 12] {
            let o = space.observe(k, side, interval, 12)?;
            let mut p = o.p;
            p.name = format!("paired_{name}_{interval}");
            let path = out.join(format!("{name}.json"));
            let layout = o.s.to_fixture(name, 1)?;
            if interval == INTERVAL {
                write_json(&path, &layout)?;
            } else {
                ensure!(
                    serde_json::to_value(&layout)?
                        == serde_json::from_slice::<serde_json::Value>(&fs::read(path)?)?,
                    "inconsistent layout"
                );
            }
            write_json(out.join(format!("{name}-{interval}.json")), &p)?;
            let p = p.checked(&o.s)?;
            let mut f = p.prepare(&o.s)?;
            let mut passed = 0;
            for (index, origin) in [[0, 100, 0], [15, 100, -1]].into_iter().enumerate() {
                f.origin = Some(origin);
                f.name = format!("{}_{}", p.name, index);
                for transform in Transform::all() {
                    let t = p.trial(&f, transform)?;
                    let tr = simulate(&t)?;
                    let score = t.score(&tr)?;
                    passed += usize::from(score.passed() && swept(&tr) == t.fixture.size);
                    records.push(json!({"trial":t.fixture.id,"name":name,"interval":interval,"origin":origin,"transform":format!("{transform:?}"),"matched":score.matched,"total":score.total,"failure":score.first_failure,"swept":swept(&tr)}));
                }
            }
            totals.push(json!({"name":name,"key":k,"interval":interval,"passed":passed,"trials":16,"blocks":o.s.blocks.len()}));
        }
    }
    write_json(out.join("matrix.json"), &records)?;
    Ok(json!(totals))
}

pub fn run(out: &Path) -> Result<()> {
    ensure!(!out.exists(), "choose a new directory");
    fs::create_dir_all(out)?;
    let start = Instant::now();
    let space = Space::new();
    let data = sweep(&space)?;
    let sweep_ms = start.elapsed().as_millis();
    fs::write(
        out.join("table.json"),
        serde_json::to_vec(&json!({
            "arms":space.arms,"routes":space.routes,"mechanical":space.mechanical,
            "pairs":data.rows.iter().collect::<Vec<_>>(),"halves":data.halves.iter().collect::<Vec<_>>(),"errors":data.errors
        }))?,
    )?;
    ensure!(
        data.errors.is_empty(),
        "incomplete sweep, inspect table.json"
    );
    ensure!(
        space.mechanical.len() >= BUDGET,
        "mechanical space too small"
    );
    let mut runs = vec![];
    use Method::*;
    for method in [Random, Local, Crossover, LiteralCrossover, Archive] {
        for seed in 1..=8 {
            runs.push(replay(&space, &data, method, seed));
        }
    }
    runs.push(replay(&space, &data, Mechanical, 0));
    fs::write(out.join("runs.json"), serde_json::to_vec(&runs)?)?;
    let matrix = witness(&space, &data, out)?;
    let summary = json!({
        "source":SOURCE,"status":"simulator only","engine":"TickWright","minecraft":MC,
        "os":std::env::consts::OS,"arch":std::env::consts::ARCH,
        "sweep_ms":sweep_ms,"total_ms":start.elapsed().as_millis(),"budget":BUDGET,
        "interval":INTERVAL,"cycles":2,"isolated":data.halves.len(),
        "isolated_high":data.halves.values().filter(|h|h.column&&h.passed).count(),
        "all":group(&data,None),"mirrored_arms":group(&data,Some(true)),"different_arms":group(&data,Some(false)),
        "witness":matrix
    });
    write_json(out.join("summary.json"), &summary)?;
    println!("{summary}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn half_rewards() {
        let a = "minecraft:air";
        let s = "minecraft:stone";
        assert_eq!(points(s, s, false), 5);
        assert_eq!(points(s, a, false), 10);
        assert_eq!(points("minecraft:smooth_stone", a, false), 3);
        assert_eq!(points("minecraft:smooth_stone", a, true), 10);
        assert_eq!(points("minecraft:slime_block", a, true), 3);
        assert_eq!(points(a, s, true), 0);
        assert_eq!(reward(false, 30, 18, 36), 0.);
        assert_eq!(reward(true, 29, 18, 36), 29. / 30.);
        assert_eq!(reward(true, 30, 18, 36), 1.025);
    }
    #[test]
    fn replay_respects_budget_and_seed() {
        let space = Space::new();
        let rows = (0..space.arms.len())
            .flat_map(|a| {
                (0..space.arms.len())
                    .flat_map(move |b| (0..20).map(move |r| ([a, b, r], Row::default())))
            })
            .collect();
        let data = Data {
            rows,
            halves: BTreeMap::new(),
            errors: vec![],
        };
        use Method::*;
        for method in [
            Random,
            Local,
            Crossover,
            LiteralCrossover,
            Archive,
            Mechanical,
        ] {
            let first = replay(&space, &data, method, 8);
            let second = replay(&space, &data, method, 8);
            assert_eq!(first["unique"], BUDGET);
            assert_eq!(first["order"], second["order"]);
            assert_eq!(first["signatures"], 1);
        }
    }
    #[test]
    fn adhesive_join() -> Result<()> {
        let space = Space::new();
        assert_eq!(space.arms.len(), 11);
        let k = [1, 1, 1];
        for side in 0..2 {
            let isolated = space.observe(k, Some(side), INTERVAL, 2)?;
            let half = partial(&isolated, side);
            assert!(half.passed && half.column);
            assert_eq!(half.adapted, 23. / 30.);
        }
        let joined = space.observe(k, None, INTERVAL, 2)?;
        assert!(!joined.score.passed());
        assert_eq!(behavior(&joined)[0], 63);
        assert_ne!(behavior(&joined)[1], 0);
        let repaired = space.observe([1, 2, 1], None, INTERVAL, 2)?;
        assert!(repaired.score.passed());
        assert_eq!(behavior(&repaired)[4], 1);
        assert_eq!(swept(&repaired.tr), [6, 6, 1]);
        Ok(())
    }
}
