//! Mechanism generation, power routing and simulator screening. Separate
//! server verification is always required for the exported designs.
mod build;
mod comparison;
pub use comparison::run as compare;
mod mechanics;
pub mod worker;
use crate::{MC, write_json};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::json;
use std::{fs, path::Path, time::Instant};
use tickwright_schematic::{Format, Schematic};
use tickwright_trace::Transform;

#[derive(Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Config {
    height: usize,
    floor: bool,
    intervals: [u32; 2],
    cycles: u32,
    budget: usize,
}
impl Config {
    fn validate(&self) -> Result<()> {
        let [a, b] = self.intervals;
        ensure!(
            (2..=4).contains(&self.height)
                && a >= 4
                && a < b
                && b <= 128
                && self.cycles > 0
                && self.cycles <= 128
                && 44 + 2 * self.cycles * b <= 4096
                && (1..=500000).contains(&self.budget),
            "invalid geometry, budget or intervals"
        );
        Ok(())
    }
}
fn export(dir: &Path, s: &Schematic) -> Result<()> {
    let f = s.to_fixture("paired_door", 1)?;
    write_json(dir.join("layout.json"), &f)?;
    write_json(
        dir.join("materials.json"),
        &tickwright_materials::Table::for_version(MC)?
            .list_fixture(&f.resolve(Transform::IDENTITY)?)?,
    )?;
    for (suffix, format) in [
        ("schem", Format::Sponge),
        ("litematic", Format::Litematic),
        ("nbt", Format::Structure),
    ] {
        let data = s.write(format);
        let round = Schematic::read(&data)?;
        ensure!(
            round.size == s.size && round.blocks == s.blocks,
            "round trip failed"
        );
        fs::write(dir.join(format!("build.{suffix}")), data)?;
    }
    Ok(())
}
pub fn run(config: &Path, out: &Path) -> Result<()> {
    let c: Config = serde_json::from_slice(&fs::read(config)?)?;
    c.validate()?;
    ensure!(!out.exists(), "choose a new directory");
    fs::create_dir_all(out)?;
    write_json(out.join("config.json"), &c)?;
    let start = Instant::now();
    let layouts = mechanics::enumerate(c.height);
    let viable: Vec<_> = layouts
        .iter()
        .filter_map(|l| l.cycle().map(|path| (l, path)))
        .collect();
    let routes = build::routes();
    let mut results = Vec::new();
    let mut passed = Vec::new();
    // Interleave direct routes before adding delayed components.
    for r in &routes {
        for (id, (l, _)) in viable.iter().enumerate() {
            if results.len() >= c.budget {
                break;
            }
            let (s, p) = build::design(l, *r, c.floor, c.intervals[0], 2)?;
            let mut row = json!({"layout":id,"route":r});
            match build::test(&s, &p, false) {
                Ok(Some(tr)) => {
                    let t = build::timing(&tr, &p)?;
                    let rank = (
                        s.blocks.len(),
                        l.motors(),
                        t.close_ticks + t.open_ticks,
                        t.close_ticks,
                        id,
                        *r,
                    );
                    passed.push(rank);
                    row["status"] = json!("screened");
                    row["ticks"] = json!([t.close_ticks, t.open_ticks]);
                }
                Ok(None) => row["status"] = json!("failed_checks"),
                Err(e) => {
                    row["status"] = json!("unsupported");
                    row["error"] = json!(format!("{e:#}"));
                }
            }
            results.push(row);
        }
        if results.len() >= c.budget {
            break;
        }
    }
    write_json(out.join("mechanisms.json"), &viable)?;
    write_json(out.join("screen.json"), &results)?;
    let mut summary = json!({"generated_pairs":layouts.len(),"abstract_cycles":viable.len(),"routes":routes.len(),"tried":results.len(),"screened_pass":passed.len(),"unsupported":results.iter().filter(|r|r["status"]=="unsupported").count(),"screen_seconds":start.elapsed().as_secs_f64(),"matrix_pass":false});
    passed.sort();
    let mut rejected = Vec::new();
    'finalist: for (_, _, _, _, id, r) in passed {
        let (l, path) = &viable[id];
        let (s, p) = build::design(l, r, c.floor, c.intervals[0], 2)?;
        let raw = build::test(&s, &p, false)?.context("unstable screen")?;
        let s = build::snapshot(&s, &p, &raw)?;
        let mut protocols = vec![];
        let mut timing = vec![];
        for interval in c.intervals {
            let (_, mut p) = build::design(l, r, c.floor, interval, c.cycles)?;
            build::require_reset(&mut p, &s);
            let Some(tr) = build::test(&s, &p, true)? else {
                rejected.push(json!({"layout":id,"route":r,"interval":interval}));
                continue 'finalist;
            };
            timing.push(build::timing(&tr, &p)?);
            protocols.push(p);
        }
        let best = out.join("best");
        fs::create_dir(&best)?;
        export(&best, &s)?;
        for p in protocols {
            write_json(best.join(format!("interval-{}.json", p.interval)), &p)?;
        }
        write_json(
            best.join("provenance.json"),
            &json!({"config":c,"layout":l,"route":r,"abstract_serial_witness":path,"identity_timings":timing,"game":MC,"size":s.size,"occupied":s.blocks.len(),"status":"simulation_only"}),
        )?;
        summary["matrix_pass"] = json!(true);
        break;
    }
    summary["matrix_rejected"] = json!(rejected);
    write_json(out.join("summary.json"), &summary)?;
    println!("{summary}");
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn invalid_durations_stop_before_generation() {
        let mut c = Config {
            height: 3,
            floor: true,
            intervals: [8, 12],
            cycles: 12,
            budget: 100,
        };
        c.validate().unwrap();
        for intervals in [[0, 1], [8, 8], [8, 256], [12, 11]] {
            c.intervals = intervals;
            assert!(c.validate().is_err());
        }
    }
}

#[cfg(test)]
#[test]
fn catches_temporary_floor_displacement() -> Result<()> {
    let s = crate::load(Path::new("fixtures/doors/outside/layout.json"))?;
    let p: crate::Protocol =
        serde_json::from_str(include_str!("../../fixtures/doors/outside/protocol.json"))?;
    let p = p.checked(&s)?;
    let trial = p.trial(&p.prepare(&s)?, Transform::IDENTITY)?;
    let score = trial.score(&crate::simulate(&trial)?)?;
    assert_eq!(score.matched, score.total, "sampled cells must still match");
    assert!(!score.passed());
    assert!(
        score
            .first_failure
            .unwrap()
            .contains("outside operating box")
    );
    Ok(())
}
