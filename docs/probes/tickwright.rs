//! Build as a tickwright-engine example at the revision in SIMULATORS.md.
use std::hint::black_box;
use std::path::Path;
use std::time::Instant;
use tickwright_engine::run::run;
use tickwright_trace::{FixtureSource, Transform};

fn main() -> anyhow::Result<()> {
    let fixtures = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/phase1");
    for name in ["lever_lamp", "sticky_piston_pull", "piston_door_2x2"] {
        let source = std::fs::read_to_string(fixtures.join(format!("{name}.json")))?;
        let fixed = FixtureSource::from_json(&source)?.resolve(Transform::IDENTITY)?;
        let simulate = || -> anyhow::Result<usize> {
            Ok(black_box(run(black_box(&fixed), "26.3")?).entries.len())
        };
        let entries = simulate()?;
        assert!(entries > 0);
        for _ in 0..32 {
            assert_eq!(simulate()?, entries);
        }
        let mut rates = Vec::new();
        for _ in 0..5 {
            let now = Instant::now();
            for _ in 0..1024 {
                assert_eq!(simulate()?, entries);
            }
            rates.push(1024.0 / now.elapsed().as_secs_f64());
        }
        rates.sort_by(f64::total_cmp);
        println!(
            "{name} {} gt, {entries} entries, runs/s {rates:.1?}",
            fixed.ticks
        );
    }
    Ok(())
}
