//! Bounded search. Enumerate straight-line kinematics, then route the control input.
//! Identifiers encode the full choice tuple in this fixed, versioned grammar.
use super::{MC, simulate, write_json};
use crate::protocol::{Pos, Protocol};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::{
    fs,
    path::Path,
    thread,
    time::{Instant, SystemTime, UNIX_EPOCH},
};
use tickwright_schematic::{Format, Schematic};
use tickwright_trace::{BlockState, Transform};

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
struct Config {
    target: String,
    seed: u64,
    workers: usize,
    batch: usize,
    budget: usize,
    seconds: u64,
    cycles: u32,
    interval: u32,
}
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, Ord, PartialOrd)]
struct Gene {
    rotation: u8,
    sticky: bool,
    input: u8,
    relay: Option<(u8, u8)>,
}
#[derive(Clone, Debug, Serialize, Deserialize, PartialEq, Eq, Ord, PartialOrd)]
struct Hit {
    volume: i32,
    blocks: usize,
    gene: Gene,
}
#[derive(Debug, Serialize, Deserialize)]
struct State {
    config: Config,
    grammar: u32,
    mc: String,
    space: usize,
    evaluated: usize,
    unsupported: usize,
    example_error: Option<String>,
    best_partial: u32,
    hits: Vec<Hit>,
    elapsed: f64,
    started: u64,
}
impl Config {
    fn validate(&self) -> Result<()> {
        ensure!(
            self.target == "single_extender",
            "unsupported search target"
        );
        ensure!(
            (1..=8).contains(&self.workers)
                && (1..=1024).contains(&self.batch)
                && self.budget > 0
                && self.seconds > 0,
            "bad worker, batch or run budget"
        );
        ensure!(
            (2..=32).contains(&self.cycles) && (4..=32).contains(&self.interval),
            "bad timing"
        );
        Ok(())
    }
}
fn enumerate(mut seed: u64) -> Vec<Gene> {
    let mut pop = vec![];
    for rotation in 0..4 {
        for sticky in [false, true] {
            for input in 0..9 {
                let base = Gene {
                    rotation,
                    sticky,
                    input,
                    relay: None,
                };
                pop.push(base);
                for slot in 0..9 {
                    if slot != input {
                        for kind in 0..5 {
                            pop.push(Gene {
                                relay: Some((slot, kind)),
                                ..base
                            });
                        }
                    }
                }
            }
        }
    }
    // Seeded Fisher-Yates. Wrapping arithmetic makes the sequence portable.
    for i in (1..pop.len()).rev() {
        seed = seed
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        pop.swap(i, ((seed >> 32) % (i + 1) as u64) as usize);
    }
    pop
}
fn generate(g: Gene, c: &Config) -> Result<(Schematic, Protocol)> {
    // Reserve base, payload, swept endpoint along the central row.
    let slot = |i: u8| -> Pos {
        let i = i32::from(i);
        match i {
            0..=3 => [i, 1, 0],
            4 => [0, 1, 1],
            _ => [i - 5, 1, 2],
        }
    };
    let transform = Transform {
        quarter_turns: g.rotation,
        mirror_x: false,
    };
    let raw = |p| transform.pos(p, [4, 2, 3]);
    let piston = raw([1, 1, 1]);
    let start = raw([2, 1, 1]);
    let end = raw([3, 1, 1]);
    let lever = raw(slot(g.input));
    let kind = if g.sticky { "sticky_piston" } else { "piston" };
    let mut parts = vec![
        (piston, format!("{kind}[facing=east,extended=false]")),
        (start, "smooth_stone".into()),
        (lever, "lever[face=floor,facing=north,powered=false]".into()),
    ];
    if let Some((i, k)) = g.relay {
        let name = if k == 0 {
            "redstone_wire[power=0]".to_string()
        } else {
            format!(
                "repeater[facing={},delay=1,locked=false,powered=false]",
                ["north", "south", "west", "east"][k as usize - 1]
            )
        };
        parts.push((raw(slot(i)), name));
    }
    let (mut lo, mut hi) = (end, end);
    lo[1] = 0;
    for (pos, _) in &parts {
        for j in 0..3 {
            lo[j] = lo[j].min(pos[j]);
            hi[j] = hi[j].max(pos[j]);
        }
    }
    let relative = |p: Pos| [p[0] - lo[0], p[1], p[2] - lo[2]];
    let size = relative(hi).map(|n| n + 1);
    let mut blocks = vec![];
    for (p, name) in parts {
        let [x, y, z] = relative(p);
        blocks.push(([x, 0, z], BlockState::parse("stone")?));
        blocks.push(([x, y, z], transform.state(&BlockState::parse(&name)?)));
    }
    let s = Schematic::from_blocks(size, blocks);
    let mut p = Protocol {
        name: c.target.clone(),
        inputs: vec![relative(lever)],
        cycles: c.cycles,
        interval: c.interval,
        on: vec![],
        off: vec![],
        construct: true,
        steps: vec![],
        scaffold: false,
        warmup: 8,
        before: vec![],
    };
    let facing = transform.direction("east");
    for tick in (c.interval - 1)..=c.interval {
        p.on.extend([
            (tick, relative(end), "smooth_stone".into()),
            (
                tick,
                relative(piston),
                format!("sticky_piston[extended=true,facing={facing}]"),
            ),
            (
                tick,
                relative(start),
                format!("piston_head[type=sticky,facing={facing}]"),
            ),
        ]);
        p.off.extend([
            (tick, relative(start), "smooth_stone".into()),
            (
                tick,
                relative(piston),
                format!("sticky_piston[extended=false,facing={facing}]"),
            ),
            (tick, relative(end), "air".into()),
        ]);
    }
    Ok((s, p))
}
fn assess(g: Gene, c: &Config) -> Result<(u32, Option<Hit>)> {
    let (s, p) = generate(g, c)?;
    let p = p.checked(&s)?;
    let t = p.trial(&p.prepare(&s)?, Transform::IDENTITY)?;
    let tr = simulate(&t)?;
    let score = t.score(&tr)?;
    let hit = score.passed().then(|| Hit {
        volume: s.size.iter().product(),
        blocks: s.blocks.len(),
        gene: g,
    });
    Ok(((score.matched * 10000 / score.total) as u32, hit))
}
fn checkpoint(dir: &Path, state: &State) -> Result<()> {
    let tmp = dir.join("pending.json");
    write_json(&tmp, state)?;
    fs::File::open(&tmp)?.sync_all()?;
    fs::rename(tmp, dir.join("checkpoint.json"))?;
    Ok(())
}
fn summary(s: &State) {
    println!(
        "{} | {}/{} unique, {} passed simulation, {} unsupported, {:.2}s, {:.1}/s, best volume {:?}, record threshold unconfirmed",
        s.config.target,
        s.evaluated,
        s.space,
        s.hits.len(),
        s.unsupported,
        s.elapsed,
        s.evaluated as f64 / s.elapsed.max(0.000001),
        s.hits.first().map(|h| h.volume)
    );
}
pub fn inspect(dir: &Path) -> Result<()> {
    let state: State = serde_json::from_slice(&fs::read(dir.join("checkpoint.json"))?)?;
    summary(&state);
    Ok(())
}
pub fn run(input: Option<&Path>, dir: &Path) -> Result<()> {
    let mut state: State = if let Some(path) = input {
        let config: Config = serde_json::from_slice(&fs::read(path)?)?;
        config.validate()?;
        ensure!(!dir.exists(), "choose a fresh campaign directory");
        fs::create_dir_all(dir)?;
        State {
            space: enumerate(config.seed).len(),
            config,
            grammar: 1,
            mc: MC.into(),
            evaluated: 0,
            unsupported: 0,
            example_error: None,
            best_partial: 0,
            hits: vec![],
            elapsed: 0.,
            started: SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs(),
        }
    } else {
        serde_json::from_slice(&fs::read(dir.join("checkpoint.json"))?)?
    };
    let c = state.config.clone();
    c.validate()?;
    let space = enumerate(c.seed);
    ensure!(
        state.grammar == 1
            && state.mc == MC
            && space.len() == state.space
            && state.evaluated <= space.len(),
        "incompatible checkpoint"
    );
    if input.is_some() {
        checkpoint(dir, &state)?;
    }
    let start = Instant::now();
    let prior = state.elapsed;
    let stop = state.evaluated.saturating_add(c.budget).min(space.len());
    while state.evaluated < stop && start.elapsed().as_secs() < c.seconds {
        let batch = &space[state.evaluated..stop.min(state.evaluated + c.batch)];
        let results = thread::scope(|scope| {
            let handles: Vec<_> = batch
                .chunks(batch.len().div_ceil(c.workers))
                .map(|part| scope.spawn(|| part.iter().map(|g| assess(*g, &c)).collect::<Vec<_>>()))
                .collect();
            handles
                .into_iter()
                .flat_map(|h| h.join().expect("simulation worker failed"))
                .collect::<Vec<_>>()
        });
        for entry in results {
            match entry {
                Ok((score, hit)) => {
                    state.best_partial = state.best_partial.max(score);
                    if let Some(hit) = hit {
                        state.hits.push(hit);
                    }
                }
                Err(err) => {
                    state.unsupported += 1;
                    state
                        .example_error
                        .get_or_insert_with(|| format!("{err:#}"));
                }
            }
        }
        state.hits.sort();
        state.evaluated += batch.len();
        state.elapsed = prior + start.elapsed().as_secs_f64();
        checkpoint(dir, &state)?;
        if state.evaluated % 512 == 0 {
            summary(&state);
        }
    }
    summary(&state);
    ensure!(
        state.unsupported < state.evaluated,
        "no supported runs: {:?}",
        state.example_error
    );
    if let Some(hit) = state.hits.first() {
        let (s, mut p) = generate(hit.gene, &c)?;
        p.cycles = 12;
        for (ext, fmt) in [
            ("schem", Format::Sponge),
            ("litematic", Format::Litematic),
            ("nbt", Format::Structure),
        ] {
            fs::write(dir.join(format!("best.{ext}")), s.write(fmt))?;
        }
        write_json(dir.join("best.json"), &p)?;
        write_json(dir.join("candidate.json"), &s.to_fixture("generated", 1)?)?;
        write_json(
            dir.join("provenance.json"),
            &serde_json::json!({"category":c.target,"id":hit,"strategy":"seeded enumeration v1","seed":c.seed,"started_unix":state.started,"simulation":"Tickwright 5ad71da","mc":MC,"parents":[],"imports":[],"status":"requires_authoritative_validation"}),
        )?;
        println!(
            "{} — awaiting independent verification",
            dir.join("best.schem").display()
        );
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn order_is_reproducible_and_unique() {
        let pop = enumerate(17);
        assert_eq!(pop, enumerate(17));
        assert_ne!(pop, enumerate(4));
        assert_eq!(pop.len(), 2952);
        assert_eq!(
            pop.iter().collect::<std::collections::BTreeSet<_>>().len(),
            pop.len()
        );
    }
    #[test]
    fn every_hit_reconstructs() -> Result<()> {
        let c: Config = serde_json::from_str(include_str!("../examples/extender.json"))?;
        let g = enumerate(c.seed)
            .into_iter()
            .find(|g| g.sticky && g.input == 4 && g.relay.is_none())
            .ok_or_else(|| anyhow::anyhow!("candidate"))?;
        assert!(assess(g, &c)?.1.is_some());
        assert!(assess(Gene { sticky: false, ..g }, &c)?.1.is_none());
        Ok(())
    }
}
