//! Physical relay for the planar stone handoff. Signals originate at one lever.
use crate::{
    MC,
    protocol::{Pos, Protocol},
    simulate, write_json,
};
use anyhow::{Context, Result, ensure};
use serde_json::json;
use std::{collections::BTreeMap, fs, path::Path, time::Instant};
use tickwright_schematic::{Format, Schematic};
use tickwright_trace::{BlockState, FixtureSource, Transform};

const INPUT: Pos = [0, 10, 5];
const SEED: [u8; 4] = [2, 2, 1, 4];
const DELAYS: [Pos; 4] = [[4, 10, 5], [5, 10, 1], [7, 8, 1], [3, 10, 2]];

fn design(delays: [u8; 4], hall: bool) -> Result<Schematic> {
    let f = FixtureSource::from_json(include_str!("../research/relay/base.json"))?;
    let source = Schematic::from_fixture(&f.resolve(Transform::IDENTITY)?)?;
    let mut blocks: BTreeMap<_, _> = source.blocks.into_iter().collect();
    for (p, d) in DELAYS.into_iter().zip(delays) {
        let b = blocks.get_mut(&p).context("missing repeater")?;
        ensure!(
            b.id == "minecraft:repeater" && (1..=4).contains(&d),
            "invalid repeater"
        );
        *b = BlockState::parse(&format!(
            "repeater[delay={d},facing={},locked=false,powered=false]",
            b.get("facing").context("facing")?
        ))?;
    }
    if hall {
        let stone = BlockState::parse("stone")?;
        for z in 0..6 {
            for i in 0..3 {
                for p in [[i + 3, 3, z], [i + 3, 7, z], [2, i + 4, z], [6, i + 4, z]] {
                    ensure!(
                        blocks.entry(p).or_insert_with(|| stone.clone()) == &stone,
                        "frame intersects circuit at {p:?}"
                    );
                }
            }
        }
    }
    Ok(Schematic::from_blocks(source.size, blocks))
}

fn protocol(s: &Schematic, hold: u32, cycles: u32) -> Protocol {
    let mut p = Protocol {
        inputs: vec![INPUT],
        name: format!("relay_hall_{hold}"),
        construct: true,
        scaffold: true,
        warmup: 900,
        interval: hold,
        cycles,
        steps: vec![],
        before: vec![],
        on: vec![],
        off: vec![],
    };
    // Check the full six-block tunnel at the end of each hold. Closed frame
    // elements in the moving plane are hidden by the panel, not scored as stone.
    for x in 0..9 {
        for y in 0..11 {
            for z in 0..6 {
                let q = [x, y, z];
                p.off.push((hold, q, s.block(q).to_string()));
                let inside = (3..6).contains(&x) && (4..7).contains(&y);
                let rim = ((3..6).contains(&x) && matches!(y, 3 | 7))
                    || ((4..7).contains(&y) && matches!(x, 2 | 6));
                if inside || (rim && z != 0) {
                    let b = if inside && z != 0 { "air" } else { "stone" };
                    for t in hold - 2..=hold {
                        p.on.push((t, q, b.into()));
                    }
                }
            }
        }
    }
    p.on.push((hold, INPUT, "lever[powered=true]".into()));
    p
}

fn screen(s: &Schematic, hold: u32, cycles: u32) -> Result<Option<String>> {
    let p = protocol(s, hold, cycles).checked(s)?;
    let t = p.trial(&p.prepare(s)?, Transform::IDENTITY)?;
    let score = t.score(&simulate(&t)?)?;
    if score.passed() {
        Ok(None)
    } else {
        Ok(Some(
            score.first_failure.context("failed without diagnosis")?,
        ))
    }
}

fn export(path: &Path, s: &Schematic) -> Result<()> {
    let f = s.to_fixture("relay_hall", 1)?;
    write_json(path.join("layout.json"), &f)?;
    write_json(
        path.join("materials.json"),
        &tickwright_materials::Table::for_version(MC)?
            .list_fixture(&f.resolve(Transform::IDENTITY)?)?,
    )?;
    for hold in [60, 72] {
        write_json(
            path.join(format!("interval-{hold}.json")),
            &protocol(s, hold, 4),
        )?;
    }
    for (suffix, format) in [
        ("schem", Format::Sponge),
        ("nbt", Format::Structure),
        ("litematic", Format::Litematic),
    ] {
        let bytes = s.write(format);
        let read = Schematic::read(&bytes)?;
        ensure!(
            s.blocks == read.blocks && s.size == read.size,
            "round trip mismatch"
        );
        fs::write(path.join(format!("build.{suffix}")), bytes)?;
    }
    Ok(())
}

fn candidate(id: u8) -> [u8; 4] {
    std::array::from_fn(|i| 1 + ((id >> (2 * i)) & 3))
}

pub fn run(out: &Path) -> Result<()> {
    fs::create_dir(out)?;
    let start = Instant::now();
    let mut rows = Vec::new();
    let mut hits = vec![];
    let mut unsupported = 0;
    for batch in 0..64u16 {
        ensure!(
            !out.join("STOP").exists(),
            "stopped after {} trials",
            rows.len()
        );
        let scored = std::thread::scope(|scope| {
            let mut pending = vec![];
            for id in 4 * batch..4 * batch + 4 {
                let delays = candidate(id as u8);
                pending.push((
                    delays,
                    scope.spawn(move || screen(&design(delays, true)?, 60, 2)),
                ));
            }
            pending
                .into_iter()
                .map(|(d, h)| (d, h.join().expect("timing worker")))
                .collect::<Vec<_>>()
        });
        for (d, r) in scored {
            let (status, detail) = match r {
                Ok(None) => {
                    hits.push(d);
                    ("screened", None)
                }
                Ok(e) => ("invalid", e),
                Err(e) => {
                    unsupported += 1;
                    ("unsupported", Some(format!("{e:#}")))
                }
            };
            rows.push(json!({"delays":d,"status":status,"detail":detail}));
        }
        if batch % 8 == 7 {
            write_json(out.join("screen.json"), &rows)?;
        }
    }
    ensure!(hits.contains(&SEED), "baseline failed");
    let s = design(SEED, true)?;
    export(out, &s)?;
    let result = json!({"tested":rows.len(),"seconds":start.elapsed().as_secs_f64(),"unsupported":unsupported,
        "screened":hits,"reference":SEED,"occupied":s.blocks.len(),"size":s.size,"vanilla_verified_by_sweep":false});
    println!("{result}");
    write_json(out.join("summary.json"), &result)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn one_switch_in_stone() -> Result<()> {
        let s = design(SEED, true)?;
        assert_eq!(s.blocks.len(), 188);
        assert_eq!(
            s.blocks
                .iter()
                .filter(|(_, b)| b.id == "minecraft:lever")
                .count(),
            1
        );
        assert_eq!(screen(&s, 60, 2)?, None);
        let mut missing = s.clone();
        missing.blocks.retain(|(q, _)| *q != [6, 9, 0]);
        assert!(screen(&missing, 60, 2)?.is_some());
        Ok(())
    }
    #[test]
    fn delay_space() {
        let a: std::collections::BTreeSet<_> = (0..=u8::MAX).map(candidate).collect();
        assert_eq!(a.len(), 256);
        assert!(a.contains(&SEED));
    }
}
