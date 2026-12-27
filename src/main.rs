mod construction;
mod door;
mod extenders;
mod folded;
mod logic;
mod protocol;
mod relay;
mod search;
mod synthesis;
mod three;
mod trapdoors;
use anyhow::{Context, Result, ensure};
use clap::{Parser, Subcommand};
use protocol::{Protocol, Trial};
use serde_json::json;
use std::{
    fs,
    path::{Path, PathBuf},
    process::Command,
    time::Instant,
};
use tickwright_schematic::{Format, Schematic};
use tickwright_trace::{Level, Trace, Transform, compare};
const MC: &str = "26.3";

#[derive(Parser)]
#[command(version, about = "Headless redstone research on Java 26.3")]
struct Cli {
    #[command(subcommand)]
    cmd: Cmd,
}
#[derive(Subcommand)]
enum Cmd {
    /// Persistent evaluator used by scripts/campaign.py
    BatchWorker,
    /// Compare how search policies compose working three-block columns
    PairedComparison { out: PathBuf },
    /// Derive, wire, construct and screen two-column doors
    Synthesize { config: PathBuf, out: PathBuf },
    /// Compare generated circuits on four logic protocols
    LogicStudy { out: PathBuf },
    /// Compare optimizers on the Nucleation-derived two-by-two door
    DoorStudy { out: PathBuf },
    /// Synthesize and test downward double piston extenders
    ExtenderStudy { out: PathBuf },
    /// Generate a three-row stone door and search timing and carrier splits
    ThreeStudy { out: PathBuf },
    /// Compare narrower and shallower wiring for the upright 3×3
    FoldedStudy { out: PathBuf },
    /// Screen one-lever pulse controllers with a complete stone hallway
    RelayStudy { out: PathBuf },
    /// Generate opposed 2×2 floor hatches
    TrapdoorStudy { out: PathBuf },
    /// Generate a bounded population from a search configuration
    Search { config: PathBuf, out: PathBuf },
    /// Continue from the last complete batch, with a fresh per-run budget
    Resume { out: PathBuf },
    /// Print the checkpoint counters and best simulated volume
    Progress { out: PathBuf },
    /// Import a schematic as a layered fixture and material list
    Import { input: PathBuf },
    /// Convert a schematic or a Tickwright source fixture to another format
    Export { input: PathBuf, output: PathBuf },
    /// Score a simulation and save full traces
    Validate {
        input: PathBuf,
        protocol: PathBuf,
        out: PathBuf,
        #[arg(long)]
        matrix: bool,
    },
    /// Compare both scores and every recorded update against Minecraft
    Verify {
        input: PathBuf,
        protocol: PathBuf,
        out: PathBuf,
        #[arg(long)]
        matrix: bool,
    },
    /// Time warmed simulation and scoring, excluding I/O
    Bench {
        input: PathBuf,
        protocol: PathBuf,
        #[arg(default_value_t = 100)]
        count: u32,
    },
}
fn load(path: &Path) -> Result<Schematic> {
    let bytes = fs::read(path).with_context(|| format!("reading {}", path.display()))?;
    if path.extension().is_some_and(|s| s == "json") {
        let f = tickwright_trace::FixtureSource::from_json(std::str::from_utf8(&bytes)?)?;
        return Schematic::from_fixture(&f.resolve(Transform::IDENTITY)?);
    }
    Schematic::read(&bytes)
}
fn write_json(p: impl AsRef<Path>, v: &impl serde::Serialize) -> Result<()> {
    fs::write(p, serde_json::to_vec_pretty(v)?)?;
    Ok(())
}
fn simulate(t: &Trial) -> Result<Trace> {
    tickwright_engine::run::run(&t.fixture, MC).context("unsupported simulation")
}
fn main() -> Result<()> {
    match Cli::parse().cmd {
        Cmd::BatchWorker => synthesis::worker::serve()?,
        Cmd::PairedComparison { out } => synthesis::compare(&out)?,
        Cmd::Synthesize { config, out } => synthesis::run(&config, &out)?,
        Cmd::LogicStudy { out } => logic::run(&out)?,
        Cmd::ExtenderStudy { out } => extenders::run(&out)?,
        Cmd::FoldedStudy { out } => folded::run(&out)?,
        Cmd::RelayStudy { out } => relay::run(&out)?,
        Cmd::ThreeStudy { out } => three::run(&out)?,
        Cmd::TrapdoorStudy { out } => trapdoors::run(&out)?,
        Cmd::DoorStudy { out } => door::run(&out)?,
        Cmd::Search { config, out } => search::run(Some(&config), &out)?,
        Cmd::Resume { out } => search::run(None, &out)?,
        Cmd::Progress { out } => search::inspect(&out)?,
        Cmd::Import { input } => {
            let s = load(&input)?;
            let f = s.to_fixture("imported", 1)?;
            let m = tickwright_materials::Table::for_version(MC)?
                .list_fixture(&f.resolve(Transform::IDENTITY)?)?;
            println!(
                "{}",
                serde_json::to_string_pretty(
                    &json!({"file_size":s.size,"occupied":s.blocks.len(),"source_data_version":s.data_version,"materials":m,"fixture":f})
                )?
            );
        }
        Cmd::Export { input, output } => {
            let s = load(&input)?;
            let bytes = s.write(Format::from_name(&output.to_string_lossy())?);
            let round = Schematic::read(&bytes)?;
            ensure!(
                round.blocks == s.blocks && round.size == s.size,
                "round-trip block mismatch"
            );
            fs::write(output, bytes)?;
        }
        Cmd::Validate {
            input,
            protocol,
            out,
            matrix,
        } => evaluate(&input, &protocol, &out, matrix, false)?,
        Cmd::Verify {
            input,
            protocol,
            out,
            matrix,
        } => evaluate(&input, &protocol, &out, matrix, true)?,
        Cmd::Bench {
            input,
            protocol,
            count,
        } => {
            ensure!(count > 0, "count must be positive");
            let p: Protocol = serde_json::from_slice(&fs::read(protocol)?)?;
            let s = load(&input)?;
            let p = p.checked(&s)?;
            let t = p.trial(&p.prepare(&s)?, Transform::IDENTITY)?;
            ensure!(t.score(&simulate(&t)?)?.passed(), "invalid benchmark");
            let start = Instant::now();
            for _ in 0..count {
                ensure!(t.score(&simulate(&t)?)?.passed(), "invalid benchmark");
            }
            let elapsed = start.elapsed().as_secs_f64();
            println!(
                "{}",
                json!({"workload":t.fixture.id,"ticks":t.fixture.ticks,"simulations":count,"seconds":elapsed,"simulations_per_second":f64::from(count)/elapsed})
            );
        }
    }
    Ok(())
}
// Equal ordered observations imply equal projections at every tick. The
// initial snapshot may be enumerated in a different order by each engine.
fn trace_difference(expected: &Trace, actual: &Trace) -> Option<String> {
    if expected.origin != actual.origin
        || expected.fixture != actual.fixture
        || expected.ticks != actual.ticks
        || expected.mc_version != actual.mc_version
        || expected.format != actual.format
        || expected.unsupported != actual.unsupported
    {
        return Some("inconsistent trace metadata".into());
    }
    let mut a = expected.initial.iter().collect::<Vec<_>>();
    let mut b = actual.initial.iter().collect::<Vec<_>>();
    a.sort_unstable();
    b.sort_unstable();
    if a == b
        && a.windows(2)
            .all(|w| (w[0].0, w[0].1, w[0].2) != (w[1].0, w[1].1, w[1].2))
        && expected.entries == actual.entries
        && expected.entities == actual.entities
        && expected.rng == actual.rng
    {
        return None;
    }
    compare(expected, actual, Level::Order)
        .err()
        .map(|d| d.to_string())
}

fn evaluate(input: &Path, protocol: &Path, out: &Path, matrix: bool, verify: bool) -> Result<()> {
    let s = load(input)?;
    let p: Protocol = serde_json::from_slice(&fs::read(protocol)?)?;
    let mut f = p.prepare(&s)?;
    ensure!(
        !out.exists(),
        "choose a new run directory to preserve earlier evidence"
    );
    fs::create_dir_all(out.join("fixtures"))?;
    fs::create_dir(out.join("engine"))?;
    write_json(out.join("protocol.json"), &p)?;
    fs::write(out.join("build.schem"), s.write(Format::Sponge))?;
    let p = p.checked(&s)?;
    let mut trials = vec![];
    let mut report = vec![];
    let mut passed = true;
    for (index, origin) in [[0, 100, 0], [15, 100, -1]]
        .into_iter()
        .enumerate()
        .take(if matrix { 2 } else { 1 })
    {
        f.origin = Some(origin);
        f.name = format!("{}_{}", p.name, index);
        for t in Transform::all()
            .into_iter()
            .take(if matrix { 8 } else { 1 })
        {
            let trial = p.trial(&f, t)?;
            let file = format!("{}.json", trial.fixture.id);
            write_json(out.join("fixtures").join(&file), &trial.fixture)?;
            let tr = simulate(&trial)?;
            fs::write(out.join("engine").join(&file), serde_json::to_vec(&tr)?)?;
            let score = trial.score(&tr)?;
            passed &= score.passed();
            report.push(json!({"fixture":trial.fixture.id,"origin":origin,"engine":score,"status":if score.passed(){"requires_authoritative_validation"}else{"invalid"}}));
            trials.push((trial, tr, file));
        }
    }
    let summary = out.join("results.json");
    write_json(&summary, &report)?;
    if verify {
        let status = Command::new("python3")
            .arg(concat!(env!("CARGO_MANIFEST_DIR"), "/scripts/vanilla.py"))
            .arg(out)
            .status()?;
        ensure!(
            status.success(),
            "capture failed, inspect {}/capture.log",
            out.display()
        );
        for ((trial, mut tr, file), row) in trials.into_iter().zip(report.iter_mut()) {
            let vanilla = Trace::from_json(&fs::read_to_string(out.join("vanilla").join(file))?)?;
            ensure!(
                vanilla.source == "vanilla" && vanilla.has_level(Level::Order),
                "missing vanilla order trace"
            );
            let score = trial.score(&vanilla)?;
            tr.canonicalize()?;
            let diff = trace_difference(&vanilla, &tr);
            passed &= score.passed() && diff.is_none();
            row["status"] = json!(if diff.is_some() {
                "simulator_divergence"
            } else if score.passed() && trial.score(&tr)?.passed() {
                "valid_for_test"
            } else {
                "invalid"
            });
            row["vanilla"] = json!(score);
            row["divergence"] = json!(diff);
        }
        write_json(summary, &report)?;
    }
    println!("{}", serde_json::to_string_pretty(&report[0])?);
    ensure!(passed, "one or more tests failed, inspect results.json");
    println!("{} cases passed", report.len());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use tickwright_trace::BlockState;
    fn switch() -> (Schematic, Protocol) {
        let s =
            Schematic::read(include_bytes!("../fixtures/nucleation/piston_switch.schem")).unwrap();
        let p = serde_json::from_str(include_str!("../fixtures/switch.json")).unwrap();
        (s, p)
    }
    #[test]
    fn compare_shortcut_preserves_order_and_rejects_metadata_changes() -> Result<()> {
        let (s, p) = switch();
        let trial = p.trial(&p.prepare(&s)?, Transform::IDENTITY)?;
        let a = simulate(&trial)?;
        let mut b = a.clone();
        assert!(trace_difference(&a, &b).is_none());
        b.ticks += 1;
        assert!(trace_difference(&a, &b).is_some());
        b.ticks -= 1;
        b.entries.remove(0);
        assert!(trace_difference(&a, &b).is_some());
        Ok(())
    }
    #[test]
    fn formats_preserve_blocks_and_behavior() -> Result<()> {
        let (s, p) = switch();
        assert_eq!(s.size, [6, 2, 3]);
        for format in [Format::Sponge, Format::Litematic, Format::Structure] {
            let round = Schematic::read(&s.write(format))?;
            assert_eq!(s.blocks, round.blocks);
            assert_eq!(s.size, round.size);
            let t = p.trial(&p.prepare(&round)?, Transform::IDENTITY)?;
            assert!(t.score(&simulate(&t)?)?.passed());
        }
        Ok(())
    }
    #[test]
    fn detect_dust_shape_change() -> Result<()> {
        let (s, _) = switch();
        let variant = load(Path::new("fixtures/switch_cross.json"))?;
        for (candidate, expected) in [(s, false), (variant, true)] {
            let p: Protocol = serde_json::from_str(include_str!("../fixtures/switch_build.json"))?;
            let p = p.checked(&candidate)?;
            let t = p.trial(&p.prepare(&candidate)?, Transform::IDENTITY)?;
            let result = t.score(&simulate(&t)?)?;
            assert_eq!(result.passed(), expected, "{result:?}");
        }
        Ok(())
    }
    #[test]
    fn missing_piston_cannot_pass() -> Result<()> {
        let (mut s, p) = switch();
        s.blocks.retain(|(_, b)| b.id != "minecraft:sticky_piston");
        let t = p.trial(&p.prepare(&s)?, Transform::IDENTITY)?;
        assert!(!t.score(&simulate(&t)?)?.passed());
        Ok(())
    }
    #[test]
    fn reject_bad_contracts() -> Result<()> {
        let (s, mut p) = switch();
        p.on[0].0 = 11;
        assert!(p.trial(&p.prepare(&s)?, Transform::IDENTITY).is_err());
        p.inputs = vec![[5, 1, 2]];
        assert!(p.prepare(&s).is_err());
        Ok(())
    }
    #[test]
    fn fail_closed_on_unknown_blocks() -> Result<()> {
        let (mut s, p) = switch();
        s.blocks[0].1 = BlockState::parse("minecraft:not_supported")?;
        let t = p.trial(&p.prepare(&s)?, Transform::IDENTITY)?;
        assert!(simulate(&t).is_err());
        Ok(())
    }
    #[test]
    fn rotations_mirrors_and_wrong_trace() -> Result<()> {
        let (s, p) = switch();
        let f = p.prepare(&s)?;
        for transform in Transform::all() {
            let t = p.trial(&f, transform)?;
            let mut trace = simulate(&t)?;
            assert!(t.score(&trace)?.passed());
            trace.origin[0] += 1;
            assert!(t.score(&trace).is_err());
        }
        Ok(())
    }
}
