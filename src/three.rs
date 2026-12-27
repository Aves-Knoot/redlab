//! One-lever stone face. Two independent upper actuators share a folded rail.
use crate::{MC, protocol::Protocol, simulate, write_json};
use anyhow::{Context, Result, ensure};
use serde::Serialize;
use serde_json::{Value, json};
use std::{fs, path::Path, thread, time::Instant};
use tickwright_schematic::{Format, Schematic};
use tickwright_trace::{BlockState, Kind, Transform};

const SIZE: [i32; 3] = [7, 9, 4];
const INPUT: [i32; 3] = [5, 8, 2];
const WARMUP: u32 = 440;
const HONEY: &str = "honey_block";
const SLIME: &str = "slime_block";

#[derive(Debug, Clone, Copy, Serialize, PartialEq, Eq, PartialOrd, Ord)]
struct Route {
    left: u8,
    right: u8,
    feed: u8,
    carrier: [&'static str; 3],
}

fn routes() -> Vec<Route> {
    let mut all = vec![];
    for left in 1..=4 {
        for right in 1..=4 {
            for feed in 1..=4 {
                for (a, b) in [(HONEY, SLIME), (SLIME, HONEY)] {
                    // Cut after one, two, or all three lanes. The latter
                    // canonicalizes both nominal splits for the uniform controls.
                    for split in 1..=3 {
                        let mut carrier = [b; 3];
                        carrier[..split].fill(a);
                        all.push(Route {
                            left,
                            right,
                            feed,
                            carrier,
                        });
                    }
                }
            }
        }
    }
    all
}

// Specify every resting dust connection, including redirected endpoints.
fn dust(edges: &str) -> String {
    let mut s = "redstone_wire[power=0".to_string();
    for dir in ["north", "east", "south", "west"] {
        let key = dir.chars().next().unwrap();
        let value = if edges.contains(key.to_ascii_uppercase()) {
            "up"
        } else if edges.contains(key) {
            "side"
        } else {
            "none"
        };
        s.push_str(&format!(",{dir}={value}"));
    }
    s.push(']');
    s
}

fn layout(r: Route) -> Result<Schematic> {
    let mut blocks = vec![];
    let mut put = |x, y, z, state: &str| -> Result<()> {
        blocks.push(([x, y, z], BlockState::parse(state)?));
        Ok(())
    };
    let delay = |n: u8, facing: &str| {
        format!("repeater[delay={n},facing={facing},locked=false,powered=false]")
    };
    // Three independent bottom lifts, a common lower rail, and two moving leaves.
    for x in 2..=4 {
        put(x, 0, 3, "sticky_piston[extended=false,facing=up]")?;
        put(x, 1, 3, "stone")?;
        put(x, 0, 2, "stone")?;
        put(x, 1, 2, &dust(if x == 4 { "wE" } else { "we" }))?;
        for y in 5..=6 {
            put(x, y, 2, r.carrier[(x - 2) as usize])?;
            put(x, y, 3, "stone")?;
        }
    }
    put(5, 0, 2, "stone")?;
    for y in 2..=4 {
        for x in [1, 5] {
            put(x, y, 3, "stone")?;
        }
    }
    // The lower feedback path takes the long way round both piston heads.
    // Its right corner also feeds a dogleg descending outside the opening.
    for (x, z, edges) in [
        (0, 2, "ne"),
        (1, 2, "ew"),
        (0, 1, "ns"),
        (5, 1, "ns"),
        (5, 2, "ns"),
    ] {
        put(x, 5, z, "obsidian")?;
        put(x, 6, z, &dust(edges))?;
    }
    for (x, y, z, edges) in [
        (6, 5, 0, "Ws"),
        (6, 4, 1, "Ns"),
        (6, 3, 2, "Nw"),
        (5, 2, 2, "nwE"),
        (5, 1, 1, "nS"),
    ] {
        put(x, y - 1, z, "stone")?;
        put(x, y, z, &dust(edges))?;
    }
    // At the rear, an upper rail taps both lamps and feeds two delayed returns.
    for x in 0..=5 {
        let motor = x == 2 || x == 4;
        put(x, 5, 0, "obsidian")?;
        put(
            x,
            6,
            0,
            &dust(match x {
                0 => "es",
                5 => "ews",
                _ => "ew",
            }),
        )?;
        put(
            x,
            7,
            0,
            if motor {
                "redstone_lamp[lit=false]"
            } else {
                "stone"
            },
        )?;
        put(
            x,
            8,
            0,
            &dust(match x {
                0 => "es",
                5 => "ws",
                2 | 4 => "ews",
                _ => "ew",
            }),
        )?;
        if motor {
            put(x, 7, 1, "observer[facing=north,powered=false]")?;
            put(
                x,
                8,
                1,
                &delay(if x == 2 { r.left } else { r.right }, "north"),
            )?;
            for y in 7..=8 {
                put(x, y, 2, "sticky_piston[extended=false,facing=down]")?;
            }
        }
    }
    for x in [0, 5] {
        put(x, 7, 1, "stone")?;
        put(x, 8, 1, &dust("ns"))?;
        put(x, 7, 2, "stone")?;
    }
    put(0, 8, 2, &dust("ne"))?;
    put(1, 7, 2, "stone")?;
    put(1, 8, 2, &delay(r.feed, "west"))?;
    put(
        INPUT[0],
        INPUT[1],
        INPUT[2],
        "lever[face=floor,facing=north,powered=false]",
    )?;
    let count = blocks.len();
    let s = Schematic::from_blocks(SIZE, blocks);
    ensure!(s.blocks.len() == count, "overlapping components");
    Ok(s)
}

fn protocol(s: &Schematic, interval: u32, cycles: u32) -> Protocol {
    let mut p = Protocol {
        name: format!("plain_three_{interval}"),
        inputs: vec![INPUT],
        interval,
        cycles,
        warmup: WARMUP,
        construct: true,
        scaffold: true,
        before: vec![],
        steps: vec![],
        on: vec![],
        off: vec![],
    };
    for tick in interval - 1..=interval {
        for x in 2..=4 {
            for y in 2..=4 {
                p.on.push((tick, [x, y, 3], "stone".into()));
            }
        }
    }
    p.on.push((interval, INPUT, "lever[powered=true]".into()));
    for y in 0..SIZE[1] {
        for z in 0..SIZE[2] {
            for x in 0..SIZE[0] {
                p.off
                    .push((interval, [x, y, z], s.block([x, y, z]).to_string()));
            }
        }
    }
    p
}

fn evaluate(r: Route) -> Result<(Value, Option<[u32; 2]>)> {
    let s = layout(r)?;
    let p = protocol(&s, 20, 2);
    let f = p.prepare(&s)?;
    let test = p.checked(&s)?.trial(&f, Transform::IDENTITY)?;
    let tr = simulate(&test)?;
    let score = test.score(&tr)?;
    let ticks = if score.passed() {
        let mut last = [0; 4];
        for e in &tr.entries {
            if e.kind == Kind::Set && e.tick > WARMUP {
                let [x, y, z] = e.pos;
                if (2..=4).contains(&x) && (3..=5).contains(&y) && (2..=3).contains(&z) {
                    let dt = e.tick - WARMUP - 1;
                    last[(dt / 20) as usize] = dt % 20 + 1;
                }
            }
        }
        ensure!(!last.contains(&0), "missing motion");
        Some([last[0].max(last[2]), last[1].max(last[3])])
    } else {
        None
    };
    Ok((
        json!({"route":r,"score":score,"ticks":ticks,"events":tr.entries.len()}),
        ticks,
    ))
}
fn export(dir: &Path, s: &Schematic, ps: &[Protocol]) -> Result<()> {
    fs::create_dir(dir)?;
    let f = s.to_fixture("plain_three", 1)?;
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
    let workers = match std::env::var("REDLAB_WORKERS") {
        Ok(v) => v.parse::<usize>().context("REDLAB_WORKERS must be 1..8")?,
        Err(_) => thread::available_parallelism().map_or(1, |n| n.get().min(8)),
    };
    ensure!((1..=8).contains(&workers), "REDLAB_WORKERS must be 1..8");
    ensure!(!out.exists(), "choose a fresh output directory");
    fs::create_dir_all(out)?;
    let all = routes();
    let start = Instant::now();
    let results = thread::scope(|scope| {
        let jobs = all
            .chunks(all.len().div_ceil(workers))
            .map(|slice| {
                scope.spawn(move || slice.iter().map(|&r| (r, evaluate(r))).collect::<Vec<_>>())
            })
            .collect::<Vec<_>>();
        jobs.into_iter()
            .flat_map(|j| j.join().expect("screen worker panicked"))
            .collect::<Vec<_>>()
    });
    let mut rows = Vec::new();
    let mut viable = Vec::new();
    let mut unsupported = 0;
    for (r, result) in results {
        match result {
            Ok((row, ticks)) => {
                if let Some([on, off]) = ticks {
                    viable.push((on + off, on, off, r));
                }
                rows.push(row);
            }
            Err(e) => {
                unsupported += 1;
                rows.push(json!({"route":r,"error":format!("{e:#}")}));
            }
        }
    }
    let mut summary = json!({"status":"simulation_only","minecraft":MC,"workers":workers,"screen_seconds":start.elapsed().as_secs_f64(),
        "generated":rows.len(),"unsupported":unsupported,"passed":viable.len(),"size":SIZE,"volume":SIZE.iter().product::<i32>()});
    write_json(out.join("screen.json"), &rows)?;
    viable.sort();
    if let Some(&(_, on, off, r)) = viable.first() {
        let s = layout(r)?;
        export(
            &out.join("best"),
            &s,
            &[protocol(&s, 20, 12), protocol(&s, 28, 12)],
        )?;
        summary["best"] = json!({"route":r,"ticks":[on,off],"occupied":s.blocks.len()});
    }
    write_json(out.join("summary.json"), &summary)?;
    println!("{summary}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn unique_routes() -> Result<()> {
        let all = routes();
        let mut seen = std::collections::BTreeSet::new();
        for r in all {
            let s = layout(r)?;
            assert_eq!(s.blocks.len(), 93);
            assert!(
                seen.insert(
                    s.blocks
                        .iter()
                        .map(|(p, b)| (*p, b.to_string()))
                        .collect::<Vec<_>>()
                )
            );
        }
        assert_eq!(seen.len(), 384);
        Ok(())
    }
    #[test]
    fn reproduces_reference() -> Result<()> {
        let r = Route {
            left: 1,
            right: 2,
            feed: 2,
            carrier: [HONEY, SLIME, SLIME],
        };
        let s = layout(r)?;
        let path = Path::new("discoveries/plain-3x3/layout.json");
        if path.exists() {
            let seed = crate::load(path)?;
            assert_eq!(s.size, seed.size);
            assert_eq!(s.blocks, seed.blocks);
        }
        let (row, times) = evaluate(r)?;
        assert!(times.is_some(), "{row}");
        Ok(())
    }
}
