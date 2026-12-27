//! Small exact synthesis study with live input and a separate dust output.
//! Strategies replay an identical evaluation table without scoring unseen rows.
use crate::{
    MC,
    protocol::{Pos, Protocol, Step},
    simulate, write_json,
};
use anyhow::{Context, Result, ensure};
use serde::Serialize;
use serde_json::json;
use std::{fs, path::Path, time::Instant};
use tickwright_schematic::{Format, Schematic};
use tickwright_trace::{BlockState, Transform};

const DATA: Pos = [0, 1, 0];
const LOCK: Pos = [1, 1, 2];
const BUDGET: usize = 48;
const SEEDS: usize = 64;

#[derive(Debug, Copy, Clone, PartialEq, Eq)]
enum Task {
    Toggle,
    Pulse,
    Stretch,
    Memory,
}

impl Task {
    fn id(self) -> &'static str {
        match self {
            Self::Toggle => "t_flip_flop",
            Self::Pulse => "pulse",
            Self::Stretch => "wide_pulse",
            Self::Memory => "memory",
        }
    }

    /// Each truth table begins and ends with all input levers and output low.
    /// Tick 1 is the input tick. Check the dust at the end of every game tick.
    fn protocol(self, output: Pos, cycles: u32) -> Protocol {
        let interval = 12;
        let phase = |click: Option<Pos>, high: std::ops::RangeInclusive<u32>| -> Step {
            let checks = (1..=interval)
                .map(|tick| {
                    let power = if high.contains(&tick) { 15 } else { 0 };
                    (tick, output, format!("redstone_wire[power={power}]"))
                })
                .collect();
            (click.into_iter().collect(), checks)
        };
        let data = Some(DATA);
        let lock = Some(LOCK);
        let steps = match self {
            Self::Toggle => vec![
                phase(data, 2..=interval),
                phase(data, 1..=interval),
                phase(data, 1..=1),
                phase(data, 0..=0),
            ],
            Self::Pulse => vec![phase(data, 2..=3); 2],
            Self::Stretch => vec![phase(data, 6..=9); 2],
            Self::Memory => vec![
                phase(data, 2..=interval), // Write one
                phase(lock, 1..=interval),
                phase(data, 1..=interval), // Input falls, retain one
                phase(None, 1..=interval),
                phase(lock, 1..=3), // Release and follow the zero
                phase(lock, 0..=0),
                phase(data, 0..=0), // Input rises, retain zero
                phase(None, 0..=0),
                phase(data, 0..=0),
                phase(lock, 0..=0),
            ],
        };
        Protocol {
            name: self.id().into(),
            inputs: if self == Self::Memory {
                vec![DATA, LOCK]
            } else {
                vec![DATA]
            },
            cycles,
            interval,
            on: vec![],
            off: vec![],
            before: vec![],
            warmup: 32,
            construct: true,
            scaffold: true,
            steps,
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
enum Gate {
    Empty,
    Stone,
    Bulb,
    Observer(&'static str),
    Comparator(&'static str),
    Repeater(&'static str, u8),
}

impl Gate {
    fn palette() -> Vec<Self> {
        let mut all = vec![Self::Empty, Self::Stone, Self::Bulb];
        for dir in ["north", "south", "east", "west"] {
            all.extend([
                Self::Observer(dir),
                Self::Comparator(dir),
                Self::Repeater(dir, 1),
                Self::Repeater(dir, 2),
            ]);
        }
        all
    }
    // A heuristic only. Some legitimate circuits use side input, feedback or
    // update order, so the exact pass still measures every orientation.
    fn orientation_cost(self, input: &str) -> u8 {
        match self {
            Self::Empty => 2,
            Self::Stone | Self::Bulb => 0,
            Self::Observer(d) | Self::Comparator(d) | Self::Repeater(d, _) => u8::from(d != input),
        }
    }

    fn state(self) -> String {
        match self {
            Self::Empty => "air".into(),
            Self::Stone => "stone".into(),
            Self::Bulb => "waxed_copper_bulb[lit=false,powered=false]".into(),
            Self::Observer(d) => format!("observer[facing={d},powered=false]"),
            Self::Comparator(d) => format!("comparator[facing={d},mode=compare,powered=false]"),
            Self::Repeater(d, n) => {
                format!("repeater[facing={d},delay={n},powered=false,locked=false]")
            }
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize)]
struct Gene {
    first: Gate,
    second: Option<Gate>,
}

fn candidates(task: Task) -> Vec<Gene> {
    let mut genes = vec![];
    let palette = Gate::palette();
    for &first in &palette {
        if task != Task::Memory {
            genes.push(Gene {
                first,
                second: None,
            });
        }
        for &second in &palette {
            genes.push(Gene {
                first,
                second: Some(second),
            });
        }
    }
    genes
}

impl Gene {
    fn build(self, task: Task, cycles: u32) -> Result<(Schematic, Protocol)> {
        let mut parts = vec![];
        let mut put = |pos: Pos, state: &str| -> Result<()> {
            if state != "air" {
                parts.push(([pos[0], 0, pos[2]], BlockState::parse("stone")?));
                parts.push((pos, BlockState::parse(state)?));
            }
            Ok(())
        };
        put(DATA, "lever[face=floor,facing=north,powered=false]")?;
        put([1, 1, 0], &self.first.state())?;
        let (width, depth, last) = if task == Task::Memory {
            put(
                [1, 1, 1],
                &self.second.context("missing control slot")?.state(),
            )?;
            put(LOCK, "lever[face=floor,facing=south,powered=false]")?;
            (3, 3, self.first)
        } else if let Some(second) = self.second {
            put([2, 1, 0], &second.state())?;
            (4, 1, second)
        } else {
            (3, 1, self.first)
        };
        let output = [width - 1, 1, 0];
        let connected = matches!(
            last,
            Gate::Observer("west") | Gate::Comparator(_) | Gate::Repeater("east" | "west", _)
        );
        put(
            output,
            if connected {
                "redstone_wire[east=side,north=none,power=0,south=none,west=side]"
            } else {
                "redstone_wire[east=side,north=side,power=0,south=side,west=side]"
            },
        )?;
        Ok((
            Schematic::from_blocks([width, 2, depth], parts),
            task.protocol(output, cycles),
        ))
    }
    fn neighbor(self, other: Self) -> bool {
        (self.first == other.first) != (self.second == other.second)
    }
}

#[derive(Debug, Serialize)]
struct Row {
    gene: Gene,
    volume: i32,
    blocks: usize,
    mismatches: Option<usize>,
    unsupported: Option<String>,
}

impl Row {
    fn rank(&self) -> (usize, i32, usize) {
        (
            self.mismatches.unwrap_or(usize::MAX),
            self.volume,
            self.blocks,
        )
    }
}

fn evaluate(task: Task, gene: Gene, cycles: u32) -> Result<Row> {
    let (s, p) = gene.build(task, cycles)?;
    let p = p.checked(&s)?;
    let trial = p.trial(&p.prepare(&s)?, Transform::IDENTITY)?;
    let mut row = Row {
        gene,
        volume: s.size.iter().product(),
        blocks: s.blocks.len(),
        mismatches: None,
        unsupported: None,
    };
    match simulate(&trial) {
        Ok(trace) if trace.unsupported.is_none() => {
            let score = trial.score(&trace)?;
            row.mismatches = Some((score.total - score.matched).max(usize::from(!score.passed())));
        }
        Ok(trace) => row.unsupported = Some(format!("{:?}", trace.unsupported)),
        Err(e) => row.unsupported = Some(format!("{e:#}")),
    }
    Ok(row)
}

#[derive(Clone, Copy, Serialize)]
#[serde(rename_all = "snake_case")]
enum Strategy {
    Random,
    HillClimb,
    FeedForward,
}

/// Shuffle once per seed. Each proposal sees only geometry and prior scores.
/// The climb restarts at the next random row after exhausting its neighbors.
fn proposals(task: Task, rows: &[Row], how: Strategy, mut seed: u64) -> Vec<usize> {
    let mut left: Vec<_> = (0..rows.len()).collect();
    for i in (1..left.len()).rev() {
        seed = seed
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        left.swap(i, ((seed >> 32) % (i + 1) as u64) as usize);
    }
    if matches!(how, Strategy::FeedForward) {
        left.sort_by_key(|&i| {
            let row = &rows[i];
            let second_input = if task == Task::Memory {
                "south"
            } else {
                "west"
            };
            let cost = row.gene.first.orientation_cost("west")
                + row
                    .gene
                    .second
                    .map_or(0, |gate| gate.orientation_cost(second_input));
            (cost, row.volume)
        });
    }
    let mut chosen = vec![];
    let mut incumbent: Option<usize> = None;
    while chosen.len() < BUDGET && !left.is_empty() {
        let index = incumbent.and_then(|best| {
            left.iter()
                .position(|&i| rows[i].gene.neighbor(rows[best].gene))
        });
        let next = left.remove(index.unwrap_or(0));
        if matches!(how, Strategy::HillClimb)
            && (index.is_none()
                || incumbent.is_none_or(|best| rows[next].rank() < rows[best].rank()))
        {
            incumbent = Some(next);
        }
        chosen.push(next);
    }
    chosen
}

fn compare(task: Task, rows: &[Row], optimum: &Row, how: Strategy) -> serde_json::Value {
    let mut hits = 0;
    let mut best_hits = 0;
    let mut first = vec![];
    for seed in 1..=SEEDS {
        let order = proposals(task, rows, how, seed as u64);
        if let Some(n) = order.iter().position(|&i| rows[i].mismatches == Some(0)) {
            hits += 1;
            first.push(n + 1);
        }
        best_hits += usize::from(order.iter().any(|&i| rows[i].rank() == optimum.rank()));
    }
    json!({"strategy":how,"successful_seeds":hits,"optimal_seeds":best_hits,"evaluations_to_first_hit_among_successes":first})
}

fn study(out: &Path, task: Task) -> Result<()> {
    let dir = out.join(task.id());
    fs::create_dir(&dir)?;
    let start = Instant::now();
    let rows = candidates(task)
        .into_iter()
        .map(|gene| evaluate(task, gene, 2))
        .collect::<Result<Vec<_>>>()?;
    let seconds = start.elapsed().as_secs_f64();
    let valid = rows.iter().filter(|r| r.mismatches == Some(0)).count();
    let unsupported = rows.iter().filter(|r| r.unsupported.is_some()).count();
    write_json(dir.join("evaluations.json"), &rows)?;
    let best = rows
        .iter()
        .filter(|r| r.mismatches == Some(0))
        .min_by_key(|r| r.rank())
        .with_context(|| {
            format!(
                "no passing {} circuit, {unsupported} unsupported",
                task.id()
            )
        })?;
    let strategies = [Strategy::Random, Strategy::HillClimb, Strategy::FeedForward]
        .map(|s| compare(task, &rows, best, s));
    let revision = include_str!("../Cargo.lock")
        .lines()
        .find(|s| s.starts_with("source = ") && s.contains("github.com/httptim/tickwright"))
        .and_then(|s| s.rsplit_once('#'))
        .map(|(_, revision)| revision.trim_end_matches('"'))
        .context("missing Tickwright pin")?;
    let provenance = json!({
        "status":"requires_authoritative_validation","minecraft":MC,"target":task.id(),
        "algorithm":"logic grammar 1, exhaustive enumeration","parent":null,"benchmark_seed":null,
        "unix_seconds":std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH)?.as_secs(),
        "tickwright_revision":revision,
        "software":env!("CARGO_PKG_VERSION"), "winner":best,"search_cycles":2,"final_cycles":12,
        "count":rows.len(),"passing":valid,"unsupported":unsupported,"seconds":seconds,
        "replay":{"seeds":SEEDS,"budget":BUDGET,"results":strategies}
    });
    let (s, p) = best.gene.build(task, 12)?;
    ensure!(
        evaluate(task, best.gene, 12)?.mismatches == Some(0),
        "longer protocol failed"
    );
    for (suffix, format) in [
        ("schem", Format::Sponge),
        ("nbt", Format::Structure),
        ("litematic", Format::Litematic),
    ] {
        let bytes = s.write(format);
        let read = Schematic::read(&bytes)?;
        ensure!(
            read.size == s.size && read.blocks == s.blocks,
            "logic export changed state"
        );
        fs::write(dir.join(format!("build.{suffix}")), bytes)?;
    }
    write_json(dir.join("layout.json"), &s.to_fixture(task.id(), 1)?)?;
    write_json(dir.join("protocol.json"), &p)?;
    write_json(dir.join("provenance.json"), &provenance)?;
    println!(
        "{}: {valid}/{} passed, {unsupported} unsupported, {seconds:.3}s, best {best:?}",
        task.id(),
        rows.len()
    );
    Ok(())
}

pub fn run(out: &Path) -> Result<()> {
    ensure!(!out.exists(), "choose a new run directory");
    fs::create_dir_all(out)?;
    for task in [Task::Toggle, Task::Pulse, Task::Stretch, Task::Memory] {
        study(out, task)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use Gate::*;

    #[test]
    fn protocols_reject_near_misses() -> Result<()> {
        for (task, first, second, bad) in [
            (
                Task::Toggle,
                Bulb,
                Some(Comparator("west")),
                Some(Repeater("west", 1)),
            ),
            (Task::Pulse, Observer("west"), None, Some(Empty)),
            (Task::Pulse, Observer("west"), Some(Stone), Some(Empty)),
            (
                Task::Stretch,
                Observer("west"),
                Some(Repeater("west", 2)),
                Some(Repeater("west", 1)),
            ),
            (
                Task::Memory,
                Repeater("west", 1),
                Some(Repeater("south", 1)),
                Some(Repeater("north", 1)),
            ),
        ] {
            let good = evaluate(task, Gene { first, second }, 2)?;
            let broken = evaluate(task, Gene { first, second: bad }, 2)?;
            assert_eq!(good.mismatches, Some(0), "{good:?}");
            assert!(broken.mismatches.is_some_and(|n| n > 0), "{broken:?}");
        }
        Ok(())
    }

    #[test]
    fn proposals_are_distinct_deterministic_and_budgeted() {
        for task in [Task::Memory, Task::Pulse] {
            let rows: Vec<_> = candidates(task)
                .into_iter()
                .map(|gene| Row {
                    gene,
                    volume: if task == Task::Memory {
                        18
                    } else if gene.second.is_none() {
                        6
                    } else {
                        8
                    },
                    blocks: 6,
                    mismatches: Some(0),
                    unsupported: None,
                })
                .collect();
            assert_eq!(rows.len(), if task == Task::Memory { 361 } else { 380 });
            for strategy in [Strategy::Random, Strategy::HillClimb, Strategy::FeedForward] {
                let trial = proposals(task, &rows, strategy, 19);
                assert_eq!(trial, proposals(task, &rows, strategy, 19));
                assert_eq!(trial.len(), BUDGET);
                assert_eq!(
                    trial.iter().collect::<std::collections::HashSet<_>>().len(),
                    BUDGET
                );
            }
        }
    }
}
