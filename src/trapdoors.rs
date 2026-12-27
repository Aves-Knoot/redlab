//! Horizontally sliding leaves around a vertical 2×2 shaft.
//! Keep bare motion, sliding side covers and a fixed rim as separate tests.
use crate::{
    MC,
    protocol::{Pos, Protocol, Score},
    simulate, write_json,
};
use anyhow::{Context, Result, ensure};
use serde::Serialize;
use serde_json::json;
use std::{fs, path::Path, time::Instant};
use tickwright_schematic::{Format, Schematic};
use tickwright_trace::{BlockState, Kind, Trace, Transform};

const DUST: &str = "redstone_wire[power=0]";
const STONE: &str = "smooth_stone";
const WARMUP: u32 = 96;
const INTERVALS: [u32; 2] = [8, 12];

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize)]
enum Profile {
    Compact,
    Deck,
    Ring,
}
impl Profile {
    fn name(self) -> &'static str {
        match self {
            Self::Compact => "compact",
            Self::Deck => "deck",
            Self::Ring => "ring",
        }
    }
    fn bounds(self) -> Pos {
        if self == Self::Ring {
            [6, 3, 4]
        } else {
            [6, 2, 3]
        }
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize)]
struct Leaf {
    honey: bool,
    driver: i32,
    bridge: bool,
}
impl Leaf {
    fn material(self) -> &'static str {
        if self.honey {
            "honey_block"
        } else {
            "slime_block"
        }
    }
    fn options(profile: Profile) -> Vec<Self> {
        let mut all = vec![];
        for honey in [false, true] {
            for alternate in [false, true] {
                all.push(Self {
                    honey,
                    driver: if profile != Profile::Deck && alternate {
                        2
                    } else {
                        1
                    },
                    bridge: profile == Profile::Deck && alternate,
                });
            }
        }
        all
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize)]
struct Key {
    profile: Profile,
    leaves: [Leaf; 2],
    lever: i32,
    isolated: bool,
}
fn keys(profile: Profile) -> Vec<Key> {
    let mut all = vec![];
    for a in Leaf::options(profile) {
        for b in Leaf::options(profile) {
            for lever in 0..6 {
                for isolated in [false, true] {
                    all.push(Key {
                        profile,
                        leaves: [a, b],
                        lever,
                        isolated,
                    });
                }
            }
        }
    }
    all
}

const SIDES: [(i32, i32, &str); 2] = [(0, 1, "east"), (5, -1, "west")];
fn layout(k: Key) -> Result<Schematic> {
    let mut blocks = vec![];
    let mut put = |x, y, z, id: &str| -> Result<()> {
        blocks.push(([x, y, z], BlockState::parse(id)?));
        Ok(())
    };
    for x in 0..6 {
        // The row faces moving adhesives. Changing the four interior
        // supports to obsidian decouples the power bus from the leaves.
        let backing = if k.isolated && (1..=4).contains(&x) {
            "obsidian"
        } else {
            "stone"
        };
        put(x, 0, 0, backing)?;
        put(
            x,
            1,
            0,
            if x == k.lever {
                "lever[face=floor,facing=north,powered=false]"
            } else {
                DUST
            },
        )?;
    }
    for (arm, (x, d, face)) in k.leaves.into_iter().zip(SIDES) {
        let adhesive = arm.material();
        let piston = format!("sticky_piston[facing={face},extended=false]");
        put(x, 0, arm.driver, &piston)?;
        for z in 1..=2 {
            put(x + d, 0, z, adhesive)?;
            put(x + d, 1, z, STONE)?;
        }
        if arm.driver == 2 {
            put(x, 0, 1, if k.isolated { "obsidian" } else { "stone" })?;
            put(x, 1, 1, DUST)?;
        }
        if k.profile == Profile::Deck {
            // The rear runner must carry the upper bridge, which pulls a
            // stone cap sideways over the extended head. A plain cap over
            // the runner cannot transmit that lateral pull.
            put(x, 0, 2, adhesive)?;
            put(x, 1, 2, if arm.bridge { adhesive } else { STONE })?;
            put(x, 1, 1, STONE)?;
        }
    }
    if k.profile == Profile::Ring {
        for x in 1..=4 {
            for z in 0..4 {
                if !shaft(x, z) {
                    put(x, 2, z, STONE)?;
                }
            }
        }
    }
    Ok(Schematic::from_blocks(k.profile.bounds(), blocks))
}
fn shaft(x: i32, z: i32) -> bool {
    (2..=3).contains(&x) && (1..=2).contains(&z)
}
fn protocol(k: Key, s: &Schematic, interval: u32, cycles: u32) -> Protocol {
    let input = [k.lever, 1, 0];
    let mut p = Protocol {
        name: format!("hatch_{}_{}", k.profile.name(), interval),
        inputs: vec![input],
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
    let [width, height, depth] = s.size;
    for t in interval - 1..=interval {
        for x in 0..width {
            for y in 0..height {
                for z in 0..depth {
                    let q = [x, y, z];
                    p.off.push((t, q, s.block(q).to_string()));
                    if shaft(x, z) {
                        // The 2×2 surface is smooth stone even when a support
                        // underneath is honey. The fixed rim must stay clear above.
                        let state = match y {
                            0 => k.leaves[(x - 2) as usize].material(),
                            1 => STONE,
                            _ => "air",
                        };
                        p.on.push((t, q, state.into()));
                    } else if y == 2 {
                        p.on.push((t, q, s.block(q).to_string()));
                    }
                }
            }
        }
        p.on.push((t, input, "lever[powered=true]".into()));
        for (arm, (x, d, face)) in k.leaves.into_iter().zip(SIDES) {
            p.on.push((
                t,
                [x, 0, arm.driver],
                format!("sticky_piston[facing={face},extended=true]"),
            ));
            p.on.push((
                t,
                [x + d, 0, arm.driver],
                format!("piston_head[facing={face},type=sticky,short=false]"),
            ));
            for z in 1..=2 {
                let carried = k.profile == Profile::Deck;
                let cap = if carried {
                    s.block([x, 1, z]).to_string()
                } else {
                    "air".into()
                };
                p.on.push((t, [x + d, 1, z], cap));
                if z != arm.driver {
                    p.on.push((
                        t,
                        [x + d, 0, z],
                        if carried { arm.material() } else { "air" }.into(),
                    ));
                }
                if carried {
                    p.on.push((t, [x, 1, z], "air".into()));
                }
            }
        }
    }
    p
}

fn screen(s: &Schematic, p: &Protocol) -> Result<(Score, Trace)> {
    let f = p.prepare(s)?;
    let trial = p.clone().checked(s)?.trial(&f, Transform::IDENTITY)?;
    let trace = simulate(&trial)?;
    Ok((trial.score(&trace)?, trace))
}

fn settled(mut s: Schematic, tr: &Trace) -> Result<Schematic> {
    for (q, b) in &mut s.blocks {
        if b.id != "minecraft:redstone_wire" {
            continue;
        }
        let mut at = *q;
        at[1] += 1; // Temporary platform below the artifact.
        let actual = tr
            .entries
            .iter()
            .rev()
            .find(|e| e.kind == Kind::Set && e.tick <= WARMUP && e.pos == at)
            .and_then(|e| e.state.as_deref())
            .context("missing wire placement")?;
        *b = BlockState::parse(actual)?;
        ensure!(
            b.id == "minecraft:redstone_wire" && b.get("power") == Some("0"),
            "wire changed"
        );
    }
    Ok(s)
}
fn latency(tr: &Trace, p: &Protocol, t: Transform, size: Pos) -> Result<[u32; 2]> {
    let columns = [[2, 1, 1], [2, 1, 2], [3, 1, 1], [3, 1, 2]].map(|q| t.pos(q, size));
    let mut worst = [0; 2];
    for i in 0..2 * p.cycles {
        let start = p.warmup + i * p.interval;
        let last = tr
            .entries
            .iter()
            .filter(|e| {
                e.kind == Kind::Set
                    && e.tick > start
                    && e.tick <= start + p.interval
                    && columns.iter().any(|q| q[0] == e.pos[0] && q[2] == e.pos[2])
            })
            .map(|e| e.tick - start)
            .max()
            .context("missing shaft motion")?;
        let slot = &mut worst[(i % 2) as usize];
        *slot = (*slot).max(last);
    }
    Ok(worst)
}
fn matrix(k: Key, s: &Schematic) -> Result<Vec<serde_json::Value>> {
    let mut records = vec![];
    for interval in INTERVALS {
        let p = protocol(k, s, interval, 12).checked(s)?;
        let mut f = p.prepare(s)?;
        for (i, origin) in [[0, 100, 0], [15, 100, -1]].into_iter().enumerate() {
            f.name = format!("{}_{}", p.name, i);
            f.origin = Some(origin);
            for t in Transform::all() {
                let trial = p.trial(&f, t)?;
                let tr = simulate(&trial)?;
                let score = trial.score(&tr)?;
                let ticks = if score.passed() {
                    Some(latency(&tr, &p, t, f.size())?)
                } else {
                    None
                };
                records.push(json!({"trial":trial.fixture.id,"origin":origin,"interval":interval,"score":score,"ticks":ticks}));
            }
        }
    }
    Ok(records)
}

fn export(out: &Path, k: Key, s: &Schematic) -> Result<()> {
    let f = s.to_fixture(k.profile.name(), 1)?;
    write_json(out.join("layout.json"), &f)?;
    write_json(
        out.join("materials.json"),
        &tickwright_materials::Table::for_version(MC)?
            .list_fixture(&f.resolve(Transform::IDENTITY)?)?,
    )?;
    for interval in INTERVALS {
        write_json(
            out.join(format!("interval-{interval}.json")),
            &protocol(k, s, interval, 12),
        )?;
    }
    for (suffix, fmt) in [
        ("schem", Format::Sponge),
        ("litematic", Format::Litematic),
        ("nbt", Format::Structure),
    ] {
        let data = s.write(fmt);
        let rt = Schematic::read(&data)?;
        ensure!(
            rt.size == s.size && rt.blocks == s.blocks,
            "format round trip failed"
        );
        fs::write(out.join(format!("build.{suffix}")), data)?;
    }
    Ok(())
}

fn study(out: &Path, profile: Profile) -> Result<serde_json::Value> {
    let dir = out.join(profile.name());
    fs::create_dir(&dir)?;
    let mut rows = vec![];
    let mut pass = vec![];
    let mut errors = 0;
    for k in keys(profile) {
        let s = layout(k)?;
        let p = protocol(k, &s, INTERVALS[0], 2);
        let mut row = json!({"key":k,"occupied":s.blocks.len()});
        match screen(&s, &p) {
            Ok((score, tr)) => {
                if score.passed() {
                    let size = [s.size[0], s.size[1] + 1, s.size[2]];
                    let ticks = latency(&tr, &p, Transform::IDENTITY, size)?;
                    row["ticks"] = json!(ticks);
                    pass.push((s.blocks.len(), ticks.iter().sum::<u32>(), ticks, k));
                }
                row["score"] = json!(score);
            }
            Err(e) => {
                errors += 1;
                row["error"] = json!(format!("{e:#}"));
            }
        }
        rows.push(row);
    }
    write_json(dir.join("screen.json"), &rows)?;
    pass.sort();
    let mut summary = json!({"profile":profile,"size":profile.bounds(),"volume":profile.bounds().iter().product::<i32>(),
        "generated":rows.len(),"passed":pass.len(),"unsupported":errors,"matrix_pass":false});
    let mut rejected = vec![];
    for (occupied, _, ticks, k) in pass {
        let s = layout(k)?;
        let (score, tr) = screen(&s, &protocol(k, &s, INTERVALS[0], 2))?;
        ensure!(score.passed(), "screen was not repeatable");
        let s = settled(s, &tr)?;
        match matrix(k, &s) {
            Err(e) => rejected.push(json!({"key":k,"error":format!("{e:#}")})),
            Ok(records) if records.iter().any(|r| r["ticks"].is_null()) => {
                rejected.push(json!({"key":k,"records":records}))
            }
            Ok(records) => {
                export(&dir, k, &s)?;
                write_json(dir.join("matrix.json"), &records)?;
                summary["matrix_pass"] = json!(true);
                summary["best"] = json!({"key":k,"occupied":occupied,"screen_ticks":ticks});
                break;
            }
        }
    }
    summary["matrix_rejected"] = json!(rejected.len());
    write_json(dir.join("rejected.json"), &rejected)?;
    Ok(summary)
}
pub fn run(out: &Path) -> Result<()> {
    ensure!(!out.exists(), "choose a new directory");
    fs::create_dir_all(out)?;
    let start = Instant::now();
    let mut results = vec![];
    for profile in [Profile::Compact, Profile::Deck, Profile::Ring] {
        results.push(study(out, profile)?);
    }
    let report = json!({"status":"simulation_only","minecraft":MC,"profiles":results,"seconds":start.elapsed().as_secs_f64()});
    write_json(out.join("summary.json"), &report)?;
    println!("{report}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn example(profile: Profile) -> Key {
        let leaf = |honey| Leaf {
            honey,
            driver: 1,
            bridge: profile == Profile::Deck,
        };
        Key {
            profile,
            leaves: [leaf(false), leaf(true)],
            lever: 0,
            isolated: true,
        }
    }

    fn observed(k: Key) -> Result<Score> {
        let s = layout(k)?;
        Ok(screen(&s, &protocol(k, &s, 8, 2))?.0)
    }

    #[test]
    fn profile_bounds_and_motion() -> Result<()> {
        for profile in [Profile::Compact, Profile::Deck, Profile::Ring] {
            let all = keys(profile);
            assert_eq!(
                all.iter().collect::<std::collections::BTreeSet<_>>().len(),
                192
            );
            let k = example(profile);
            let s = layout(k)?;
            let p = protocol(k, &s, 8, 2);
            let (score, tr) = screen(&s, &p)?;
            assert!(score.passed(), "{score:?}");
            assert_eq!(
                latency(&tr, &p, Transform::IDENTITY, [6, s.size[1] + 1, s.size[2]])?,
                [3, 1]
            );
            let s = settled(s, &tr)?;
            let p = protocol(k, &s, 12, 2);
            assert!(screen(&s, &p)?.0.passed());
            for origin in [[2, 0, 1], [2, 0, 2], [3, 0, 1], [3, 0, 2]] {
                for y in 0..s.size[1] {
                    let q = [origin[0], y, origin[2]];
                    assert!(p.off.contains(&(12, q, "minecraft:air".into())));
                }
            }
        }
        Ok(())
    }

    #[test]
    fn deck_failures_are_distinct() -> Result<()> {
        let k = example(Profile::Deck);
        let mut moving_support = k;
        moving_support.isolated = false;
        let mut missing_bridge = k;
        missing_bridge.leaves[0].bridge = false;
        let mut jam = k;
        jam.leaves[1].honey = false;
        for (key, reason) in [
            (moving_support, "outside operating box"),
            (missing_bridge, "tick 103"),
            (jam, "tick 111"),
        ] {
            let failure = observed(key)?.first_failure.context("negative passed")?;
            assert!(failure.contains(reason), "{failure}");
        }
        Ok(())
    }
}
