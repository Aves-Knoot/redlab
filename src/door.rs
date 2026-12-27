//! Seeded ablation of the Nucleation opposing-piston door topology.
//! Sweep short wiring runs, lever positions, side clearances and stone supports.
use super::{simulate, write_json};
use crate::protocol::Protocol;
use anyhow::{Context, Result, ensure};
use serde::Serialize;
use std::{fs, path::Path, time::Instant};
use tickwright_schematic::{Format, Schematic};
use tickwright_trace::{BlockState, Transform};

#[derive(Debug, Clone, Copy, Serialize, PartialEq, Eq, PartialOrd, Ord)]
struct Layout {
    left: i32,
    right: i32,
    lever: i32,
    trim_left: i32,
    trim_right: i32,
    full_floor: bool,
}
const SEED: Layout = Layout {
    left: 1,
    right: 1,
    lever: 0,
    trim_left: 0,
    trim_right: 1,
    full_floor: true,
};

impl Layout {
    fn width(self) -> i32 {
        6 + self.left + self.right
    }
    fn neighbors(self, b: Self) -> bool {
        let deltas = [
            self.left - b.left,
            self.right - b.right,
            self.lever - b.lever,
            self.trim_left - b.trim_left,
            self.trim_right - b.trim_right,
            i32::from(self.full_floor) - i32::from(b.full_floor),
        ];
        deltas.iter().filter(|&&n| n != 0).count() == 1
    }
    fn design(self, cycles: u32) -> Result<(Schematic, Protocol)> {
        let w = self.width();
        let mut blocks = vec![];
        let mut put = |x, y, name: &str| -> Result<()> {
            blocks.push(([x, y, 0], BlockState::parse(name)?));
            Ok(())
        };
        let mut test = Protocol {
            name: "door_2x2".into(),
            inputs: vec![[self.lever, 4, 0]],
            cycles,
            interval: 10,
            on: vec![],
            off: vec![],
            warmup: 28,
            before: vec![],
            construct: true,
            steps: vec![],
            scaffold: false,
        };
        for x in 0..w {
            if self.full_floor || matches!(x - self.left, 0 | 1 | 4 | 5) {
                put(x, 0, "stone")?;
            }
            put(x, 3, "stone")?;
            if x == self.lever {
                put(x, 4, "lever[face=floor,facing=north,powered=false]")?;
            } else if (self.trim_left..w - self.trim_right).contains(&x) {
                put(
                    x,
                    4,
                    "redstone_wire[east=side,north=none,power=0,south=none,west=side]",
                )?;
            }
        }
        for y in 1..=2 {
            for (base, dir, facing) in [(self.left, 1, "east"), (self.left + 5, -1, "west")] {
                let payload = base + dir;
                let opening = base + 2 * dir;
                put(
                    base,
                    y,
                    &format!("sticky_piston[extended=false,facing={facing}]"),
                )?;
                put(payload, y, "smooth_stone")?;
                test.before.push((28, [opening, y, 0], "air".into()));
                for tick in [8, 9, 10] {
                    test.on.extend([
                        (tick, [opening, y, 0], "smooth_stone".into()),
                        (tick, [base, y, 0], "sticky_piston[extended=true]".into()),
                        (tick, [payload, y, 0], "piston_head[type=sticky]".into()),
                    ]);
                    test.off.extend([
                        (tick, [opening, y, 0], "air".into()),
                        (tick, [base, y, 0], "sticky_piston[extended=false]".into()),
                        (tick, [payload, y, 0], "smooth_stone".into()),
                    ]);
                }
            }
        }
        Ok((Schematic::from_blocks([w, 5, 1], blocks), test))
    }
}
#[derive(Debug, Serialize)]
struct Row {
    layout: Layout,
    volume: i32,
    blocks: usize,
    passed: bool,
}
fn evaluate(layout: Layout) -> Result<Row> {
    let (s, test) = layout.design(3)?;
    let p = test.checked(&s)?;
    let t = p.trial(&p.prepare(&s)?, Transform::IDENTITY)?;
    let score = t.score(&simulate(&t)?)?;
    Ok(Row {
        layout,
        volume: layout.width() * 5,
        blocks: s.blocks.len(),
        passed: score.passed(),
    })
}
fn layouts() -> Vec<Layout> {
    let mut result = vec![];
    for left in 0..=1 {
        for right in 0..=1 {
            for full_floor in [false, true] {
                for trim_left in 0..=1 {
                    for trim_right in 0..=1 {
                        for lever in trim_left..6 + left + right - trim_right {
                            result.push(Layout {
                                left,
                                right,
                                lever,
                                trim_left,
                                trim_right,
                                full_floor,
                            });
                        }
                    }
                }
            }
        }
    }
    result
}
fn save(dir: &Path, layout: Layout) -> Result<()> {
    fs::create_dir(dir)?;
    let (s, p) = layout.design(12)?;
    write_json(dir.join("protocol.json"), &p)?;
    write_json(dir.join("layout.json"), &s.to_fixture("door_2x2", 1)?)?;
    for (suffix, format) in [
        ("schem", Format::Sponge),
        ("nbt", Format::Structure),
        ("litematic", Format::Litematic),
    ] {
        fs::write(dir.join(format!("build.{suffix}")), s.write(format))?;
    }
    Ok(())
}
pub fn run(out: &Path) -> Result<()> {
    ensure!(!out.exists(), "choose a new run directory");
    let start = Instant::now();
    let rows = layouts()
        .into_iter()
        .map(evaluate)
        .collect::<Result<Vec<_>>>()?;
    let elapsed = start.elapsed().as_secs_f64();
    let start_index = rows
        .iter()
        .position(|r| r.layout == SEED)
        .context("seed missing")?;
    ensure!(rows[start_index].passed, "baseline failed");
    let rank = |i: usize| {
        (
            !rows[i].passed,
            rows[i].volume,
            rows[i].blocks,
            rows[i].layout,
        )
    };
    let best = (0..rows.len()).min_by_key(|&i| rank(i)).unwrap();
    fs::create_dir_all(out)?;
    save(&out.join("baseline"), SEED)?;
    save(&out.join("optimized"), rows[best].layout)?;
    write_json(out.join("trials.json"), &rows)?;
    // Replay against the same finite table. Each policy sees validity only after
    // selecting an index. All begin with the same known working seed.
    let mut stats = vec![];
    for strategy in ["random", "local", "size_first", "connected_first"] {
        let mut volumes = vec![];
        let mut optimal = 0;
        let mut costs = vec![];
        for seed in 1..=32 {
            let mut rng = seed as u64;
            let mut remaining: Vec<_> = (0..rows.len()).filter(|&i| i != start_index).collect();
            for i in (1..remaining.len()).rev() {
                rng = rng
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407);
                remaining.swap(i, ((rng >> 32) % (i as u64 + 1)) as usize);
            }
            let mut current = start_index;
            for _ in 0..12 {
                let j = match strategy {
                    "random" => 0,
                    "local" => remaining
                        .iter()
                        .position(|&i| rows[current].layout.neighbors(rows[i].layout))
                        .unwrap_or(0),
                    _ => (0..remaining.len())
                        .min_by_key(|&j| {
                            let row = &rows[remaining[j]];
                            // A short wire that stops before one piston column
                            // is a poor first bet for this specific control path.
                            let layout = row.layout;
                            let short =
                                layout.trim_left > layout.left || layout.trim_right > layout.right;
                            (
                                strategy == "connected_first" && short,
                                row.volume,
                                row.blocks,
                            )
                        })
                        .unwrap(),
                };
                let i = remaining.remove(j);
                if rows[i].passed
                    && (rows[i].volume, rows[i].blocks)
                        < (rows[current].volume, rows[current].blocks)
                {
                    current = i;
                }
            }
            let r = &rows[current];
            volumes.push(r.volume);
            costs.push(r.blocks);
            if (r.volume, r.blocks) == (rows[best].volume, rows[best].blocks) {
                optimal += 1;
            }
        }
        stats.push(serde_json::json!({"strategy":strategy,"runs":32,"additional_trials":12,"best_in_family":optimal,"volumes":volumes,"blocks":costs}));
    }
    let summary = serde_json::json!({"source":"Schem-at Nucleation piston_door2x2, adapted","mc":crate::MC,"seconds":elapsed,"trials":rows.len(),"passed":rows.iter().filter(|r|r.passed).count(),"baseline":rows[start_index],"best":rows[best],"replay":stats});
    write_json(out.join("comparison.json"), &summary)?;
    println!(
        "{} trials in {elapsed:.3}s. Seed {:?}. Best {:?}. Independent verification required.",
        rows.len(),
        rows[start_index],
        rows[best]
    );
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn baseline_and_incomplete_wiring() -> Result<()> {
        assert!(evaluate(SEED)?.passed);
        assert!(
            !evaluate(Layout {
                left: 0,
                right: 0,
                trim_left: 1,
                trim_right: 1,
                lever: 2,
                ..SEED
            })?
            .passed
        );
        Ok(())
    }
}

#[cfg(test)]
mod direction_regression {
    use super::*;
    #[test]
    fn single_repeater_prevents_orientation_dependent_failure() -> Result<()> {
        for name in ["three_direct", "three_delayed"] {
            let stem = Path::new("fixtures/doors").join(name);
            let s = crate::load(&stem.with_extension("schem"))?;
            let p: Protocol = serde_json::from_slice(&fs::read(stem.with_extension("json"))?)?;
            let mut f = p.prepare(&s)?;
            for origin in [[0, 100, 0], [15, 100, -1]] {
                f.origin = Some(origin);
                for transform in Transform::all() {
                    let t = p.trial(&f, transform)?;
                    let score = t.score(&simulate(&t)?)?;
                    let failure = name == "three_direct"
                        && matches!(
                            transform.to_string().as_str(),
                            "r0" | "r90" | "mr180" | "mr270"
                        );
                    assert_eq!(score.passed(), !failure, "{name} {origin:?} {transform}");
                    if failure {
                        if transform == Transform::IDENTITY {
                            assert_eq!(
                                score.first_failure.as_deref(),
                                Some(
                                    "tick 20, [2, 1, 0]: expected minecraft:air, got minecraft:stone"
                                )
                            );
                        }
                        assert!(
                            score
                                .first_failure
                                .as_deref()
                                .unwrap()
                                .starts_with("tick 20,")
                        );
                    }
                }
            }
        }
        Ok(())
    }
}
