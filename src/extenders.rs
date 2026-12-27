//! Timing and folded wiring search for a downward double sticky extender.
//! The placement simulation must finish the stroke and restore the whole box.
use crate::{
    MC,
    protocol::{Pos, Protocol},
    simulate, write_json,
};
use anyhow::{Context, Result, ensure};
use serde::Serialize;
use serde_json::json;
use std::{fs, path::Path, time::Instant};
use tickwright_schematic::{Format, Schematic};
use tickwright_trace::{BlockState, Kind, Trace, Transform};

const WARMUP: u32 = 120;
const INTERVALS: [u32; 2] = [20, 28];
const WIRE: &str = "redstone_wire[power=0]";
const PISTON: &str = "sticky_piston[facing=down,extended=false]";
const LOAD: &str = "smooth_stone";

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize)]
struct Route {
    // Zero means bypass. Nonzero lengths are redstone ticks.
    feed: u32,
    hold: u32,
    pickup: u32,
    edge: bool,
    passive: bool,
    release: bool,
}
fn routes() -> Vec<Route> {
    let mut all = Vec::new();
    for feed in 0..=4 {
        for hold in 1..=4 {
            // Include a buildable observer-free ablation with no return
            // pulse. Repeater stacks are retained as placement negatives.
            for release in [false, true] {
                all.push(Route {
                    feed,
                    hold,
                    pickup: 0,
                    edge: false,
                    passive: true,
                    release,
                });
            }
            for pickup in 0..=4 {
                for edge in [false, true] {
                    for release in [false, true] {
                        all.push(Route {
                            feed,
                            hold,
                            pickup,
                            edge,
                            passive: false,
                            release,
                        });
                    }
                }
            }
        }
    }
    all
}

fn delay(facing: &str, ticks: u32) -> String {
    if ticks == 0 {
        WIRE.into()
    } else {
        format!("repeater[delay={ticks},facing={facing},locked=false,powered=false]")
    }
}

fn layout(r: Route) -> Result<Schematic> {
    // Fold an outbound wire and a delayed return over a second signal path.
    // Inserting a pulse stretcher adds one cell to *both* upper paths.
    let end = 2 + i32::from(r.pickup > 0);
    let mut blocks = Vec::new();
    let mut put = |x, y, z, s: &str| -> Result<()> {
        blocks.push(([x, y, z], BlockState::parse(s)?));
        Ok(())
    };
    for y in [3, 4] {
        put(0, y, end, PISTON)?;
    }
    put(0, 2, end, LOAD)?;
    put(1, 4, end, "lever[face=floor,facing=north,powered=false]")?;
    for z in 0..=end {
        put(1, 3, z, "stone")?;
    }
    if r.release {
        put(1, 1, end, "stone")?;
        put(1, 2, end, WIRE)?;
    }
    for x in 0..=1 {
        put(x, 4, 0, WIRE)?;
    }
    for z in 1..end {
        put(
            1,
            4,
            z,
            &delay("south", if z == end - 1 { r.feed } else { 0 }),
        )?;
        if z == 1 {
            put(0, 4, z, &delay("north", r.hold))?;
        } else {
            put(0, 4, z, "stone")?;
        }
    }
    if r.passive {
        put(0, 3, 0, "stone")?;
        put(0, 3, 1, "stone")?;
    } else if r.edge {
        put(0, 3, 0, "redstone_lamp[lit=false]")?;
        put(0, 3, 1, "observer[facing=north,powered=false]")?;
    } else {
        // Observer-free control. Conduct from the same dust through the
        // corner block, using a plain repeater in place of edge detection.
        put(0, 3, 0, "stone")?;
        put(0, 3, 1, &delay("north", 1))?;
        put(0, 2, 1, "stone")?;
    }
    if r.pickup > 0 {
        put(0, 2, 2, "stone")?;
        put(0, 3, 2, &delay("north", r.pickup))?;
    }
    Ok(Schematic::from_blocks([2, 5, end + 1], blocks))
}

fn protocol(s: &Schematic, interval: u32, cycles: u32) -> Protocol {
    let [width, height, depth] = s.size;
    let end = depth - 1;
    let mut p = Protocol {
        name: format!("down_double_{interval}"),
        inputs: vec![[1, 4, end]],
        interval,
        cycles,
        warmup: WARMUP,
        construct: true,
        scaffold: true,
        before: vec![],
        on: vec![],
        off: vec![],
        steps: vec![],
    };
    let head = "piston_head[facing=down,short=false,type=sticky]";
    let base = "sticky_piston[facing=down,extended=true]";
    for t in interval - 2..=interval {
        for (y, state) in [LOAD, head, base, head, base].iter().enumerate() {
            p.on.push((t, [0, y as i32, end], (*state).into()));
        }
        p.on.push((t, p.inputs[0], "lever[powered=true]".into()));
        for x in 0..width {
            for y in 0..height {
                for z in 0..depth {
                    let pos = [x, y, z];
                    p.off.push((t, pos, s.block(pos).to_string()));
                }
            }
        }
    }
    p
}

fn trial(s: &Schematic, p: &Protocol) -> Result<(Trace, crate::protocol::Score)> {
    let f = p.prepare(s)?;
    let test = p.clone().checked(s)?.trial(&f, Transform::IDENTITY)?;
    let tr = simulate(&test)?;
    let score = test.score(&tr)?;
    Ok((tr, score))
}

// Fill in dust connection properties only after all specified states pass.
// The subsequent matrix checks the fully specified build before every run.
fn freeze(s: &Schematic, tr: &Trace) -> Result<Schematic> {
    let mut blocks = s.blocks.clone();
    for (pos, b) in &mut blocks {
        if b.id != "minecraft:redstone_wire" {
            continue;
        }
        let mut at = *pos;
        at[1] += 1;
        let actual = tr
            .entries
            .iter()
            .rev()
            .find(|e| e.tick <= WARMUP && e.kind == Kind::Set && e.pos == at)
            .and_then(|e| e.state.as_deref())
            .context("missing dust placement")?;
        *b = BlockState::parse(actual)?;
        ensure!(
            b.id == "minecraft:redstone_wire" && b.get("power") == Some("0"),
            "changed initial dust"
        );
    }
    Ok(Schematic::from_blocks(s.size, blocks))
}

// Worst final write in the moving column. Transforming the column separately
// lets rotated cases contribute instead of assuming direction independence.
fn timing(tr: &Trace, p: &Protocol, axis: Pos) -> Result<[u32; 2]> {
    let mut max = [0; 2];
    for i in 0..2 * p.cycles {
        let start = p.warmup + i * p.interval;
        let last = tr
            .entries
            .iter()
            .filter(|e| {
                e.kind == Kind::Set
                    && e.tick > start
                    && e.tick <= start + p.interval
                    && e.pos[0] == axis[0]
                    && e.pos[2] == axis[2]
            })
            .map(|e| e.tick - start)
            .max()
            .context("missing actuator motion")?;
        let slot = &mut max[(i % 2) as usize];
        *slot = (*slot).max(last);
    }
    Ok(max)
}

fn matrix(s: &Schematic) -> Result<(Vec<Protocol>, Vec<serde_json::Value>)> {
    let mut records = vec![];
    let mut protocols = vec![];
    for interval in INTERVALS {
        let p = protocol(s, interval, 12);
        let mut f = p.prepare(s)?;
        let full = p.clone().checked(s)?;
        for (i, origin) in [[0, 100, 0], [15, 100, -1]].into_iter().enumerate() {
            f.origin = Some(origin);
            f.name = format!("{}_{}", p.name, i);
            for t in Transform::all() {
                let test = full.trial(&f, t)?;
                let tr = simulate(&test)?;
                let score = test.score(&tr)?;
                let axis = t.pos([0, 1, s.size[2] - 1], f.size());
                let ticks = if score.passed() {
                    Some(timing(&tr, &p, axis)?)
                } else {
                    None
                };
                records.push(json!({"trial":test.fixture.id,"origin":origin,"interval":interval,"score":score,"ticks":ticks}));
            }
        }
        protocols.push(p);
    }
    Ok((protocols, records))
}

fn export(dir: &Path, s: &Schematic, ps: &[Protocol]) -> Result<()> {
    fs::create_dir(dir)?;
    let f = s.to_fixture("down_double", 1)?;
    write_json(dir.join("layout.json"), &f)?;
    write_json(
        dir.join("materials.json"),
        &tickwright_materials::Table::for_version(MC)?
            .list_fixture(&f.resolve(Transform::IDENTITY)?)?,
    )?;
    for p in ps {
        write_json(dir.join(format!("interval-{}.json", p.interval)), p)?;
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
        fs::write(dir.join(format!("build.{suffix}")), bytes)?;
    }
    Ok(())
}
pub fn run(out: &Path) -> Result<()> {
    ensure!(!out.exists(), "choose a new directory");
    fs::create_dir_all(out)?;
    let start = Instant::now();
    let mut rows = vec![];
    let mut passed = vec![];
    let mut unsupported = 0;
    for r in routes() {
        let s = layout(r)?;
        let p = protocol(&s, INTERVALS[0], 2);
        let volume = s.size.iter().product::<i32>();
        let mut row = json!({"route":r,"size":s.size,"volume":volume,"occupied":s.blocks.len()});
        match trial(&s, &p) {
            Ok((tr, score)) => {
                if score.passed() {
                    let ticks = timing(&tr, &p, [0, 1, s.size[2] - 1])?;
                    row["ticks"] = json!(ticks);
                    passed.push((volume, s.blocks.len(), ticks.iter().sum::<u32>(), ticks, r));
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
    passed.sort();
    let mut summary = json!({"status":"simulation_only","minecraft":MC,"intervals":INTERVALS,
        "generated":rows.len(),"passed":passed.len(),"unsupported":unsupported,
        "screen_seconds":start.elapsed().as_secs_f64(),"matrix_pass":false});
    let mut rejected = vec![];
    for (volume, occupied, _, ticks, r) in passed {
        let s = layout(r)?;
        let (tr, score) = trial(&s, &protocol(&s, INTERVALS[0], 2))?;
        ensure!(score.passed(), "screen was not repeatable");
        let s = freeze(&s, &tr)?;
        match matrix(&s) {
            Err(e) => {
                rejected.push(json!({"route":r,"error":format!("{e:#}")}));
            }
            Ok((protocols, records)) => {
                if records.iter().any(|v| v["ticks"].is_null()) {
                    rejected.push(json!({"route":r,"matrix":records}));
                    continue;
                }
                let dir = out.join("best");
                export(&dir, &s, &protocols)?;
                write_json(dir.join("matrix.json"), &records)?;
                summary["best"] = json!({"route":r,"occupied":occupied,"size":s.size,"volume":volume,"screen_ticks":ticks});
                summary["matrix_pass"] = json!(true);
                break;
            }
        }
    }
    summary["matrix_rejected"] = json!(rejected.len());
    write_json(out.join("rejected.json"), &rejected)?;
    write_json(out.join("summary.json"), &summary)?;
    println!("{summary}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn route_identity_and_footprint() -> Result<()> {
        let keys = routes();
        assert_eq!(
            keys.iter().collect::<std::collections::BTreeSet<_>>().len(),
            440
        );
        for r in keys {
            let s = layout(r)?;
            assert_eq!(s.size, [2, 5, 3 + i32::from(r.pickup > 0)]);
            assert!(s.blocks.iter().all(|(q, _)| q[1] > 0));
        }
        Ok(())
    }
    #[test]
    fn release_path_matters() -> Result<()> {
        for release in [false, true] {
            let s = layout(Route {
                feed: 1,
                hold: 1,
                pickup: 0,
                edge: true,
                passive: false,
                release,
            })?;
            let p = protocol(&s, 20, 2);
            let (tr, score) = trial(&s, &p)?;
            assert_eq!(score.passed(), release, "{:?}", score.first_failure);
            if release {
                let s = freeze(&s, &tr)?;
                assert!(trial(&s, &protocol(&s, 28, 3))?.1.passed());
            }
        }
        Ok(())
    }
}
