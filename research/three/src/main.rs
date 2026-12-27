mod motion;
mod ports;
use anyhow::{Context, Result, ensure};
use motion::{Grid, LENGTH, Outcome, WIDTH, adhesive, closed, cycle, payload, toggle};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{collections::HashSet, env, fs};

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Config {
    boxes: Vec<[usize; 3]>,
    rows: Vec<String>,
    single_stage_masks: Vec<u8>,
    double_stage_masks: Vec<u8>,
    max_strokes: usize,
    max_states_per_layout: usize,
    replays: usize,
}

fn unique<T: std::hash::Hash + Eq>(v: &[T]) -> bool {
    !v.is_empty() && v.iter().collect::<HashSet<_>>().len() == v.len()
}

impl Config {
    fn validate(&self) -> Result<()> {
        ensure!(
            unique(&self.boxes)
                && self
                    .boxes
                    .iter()
                    .all(|b| b.iter().all(|n| (1..56).contains(n))
                        && b.iter().product::<usize>() < 56),
            "boxes must be unique, positive and below 56 volume"
        );
        ensure!(
            unique(&self.rows)
                && self
                    .rows
                    .iter()
                    .all(|s| s.len() == WIDTH && s.bytes().all(payload)),
            "rows must be unique triples of S, L or H"
        );
        for masks in [&self.single_stage_masks, &self.double_stage_masks] {
            ensure!(
                unique(masks) && masks.iter().all(|n| (1..=7).contains(n)),
                "select distinct masks 1..7"
            );
        }
        ensure!(
            (1..=64).contains(&self.max_strokes)
                && (1..=100_000).contains(&self.max_states_per_layout)
                && (1..=100).contains(&self.replays),
            "invalid bounds"
        );
        Ok(())
    }
}

fn layout(low: usize, drives: [u8; 2], rows: [&str; 3]) -> Grid {
    let mut g = [b'.'; WIDTH * LENGTH];
    for (stages, mask, piston) in [(low, drives[0], b'^'), (3 - low, drives[1], b'v')] {
        for y in 0..stages {
            let pos = if piston == b'^' { y } else { LENGTH - 1 - y };
            for x in 0..WIDTH {
                if (mask >> x) & 1 == 1 {
                    g[pos * WIDTH + x] = piston;
                }
            }
        }
    }
    for (idx, row) in rows.iter().enumerate() {
        let y = if idx < low { low + idx } else { low + idx + 3 };
        g[y * WIDTH..(y + 1) * WIDTH].copy_from_slice(row.as_bytes());
    }
    g
}

fn diagram(grid: &Grid) -> Vec<&str> {
    grid.as_chunks::<WIDTH>()
        .0
        .iter()
        .map(|row| std::str::from_utf8(row).unwrap())
        .collect()
}

#[derive(Clone)]
struct Witness {
    initial: Grid,
    start: usize,
    path: Vec<usize>,
    pistons: usize,
    sticky_payload: usize,
    sticky_frame: usize,
}

impl Witness {
    fn new(initial: Grid, start: usize, path: Vec<usize>) -> Self {
        let pistons = initial
            .iter()
            .filter(|&&b| matches!(b, b'^' | b'v'))
            .count();
        let sticky_payload = initial.iter().copied().filter(|&b| adhesive(b)).count();
        let sticky_frame = [start - 1, start + 3]
            .iter()
            .map(|&y| {
                initial[WIDTH * y..WIDTH * (y + 1)]
                    .iter()
                    .copied()
                    .filter(|&b| adhesive(b))
                    .count()
            })
            .sum();
        Self {
            initial,
            start,
            path,
            pistons,
            sticky_payload,
            sticky_frame,
        }
    }

    fn replay(&self, repeats: usize) -> Result<Value> {
        let mut steps = vec![];
        let mut grid = self.initial;
        let opening = self.start * WIDTH..(self.start + 3) * WIDTH;
        ensure!(
            grid[opening.clone()].iter().all(|&b| b == b'.'),
            "obstructed initial opening"
        );
        for run in 0..repeats {
            let mut shut = false;
            for &i in &self.path {
                let extend = matches!(grid[i], b'^' | b'v');
                grid = toggle(grid, i).context("illegal witness action")?;
                let now_closed = closed(&grid, self.start);
                shut |= now_closed;
                ensure!(
                    grid.iter().copied().filter(|&b| payload(b)).count() == 9,
                    "lost payload"
                );
                if run == 0 {
                    steps.push(json!({
                        "base_xy": [i%WIDTH, i/WIDTH],
                        "extend": extend,
                        "rows": diagram(&grid),
                        "closed": now_closed
                    }));
                }
            }
            ensure!(
                shut && grid == self.initial,
                "failed to close and restore the complete initial grid"
            );
        }
        Ok(json!({
            "initial_rows": diagram(&self.initial),
            "aperture_y": self.start,
            "pistons": self.pistons,
            "occupied_open": self.pistons+9,
            "sticky_payload": self.sticky_payload,
            "sticky_at_open_frame": self.sticky_frame,
            "strokes": self.path.len(),
            "replayed_cycles": repeats,
            "steps": steps
        }))
    }
}

#[derive(Serialize, Default)]
struct Counts {
    layouts: usize,
    states_stored: usize,
    cycles: usize,
    exhausted_within_bound: usize,
    capped: usize,
    all_stone_cycles: usize,
    stone_frame_cycles: usize,
}

fn search(config: &Config, mut visit: impl FnMut(&Witness) -> Result<()>) -> Result<Value> {
    let mut counts = Counts::default();
    let mut fewest: Option<Witness> = None;
    let mut smooth: Option<Witness> = None;
    let light = |p: &Witness| (p.pistons, p.path.len(), p.sticky_payload, p.sticky_frame);
    let covered = |p: &Witness| (p.sticky_frame, p.sticky_payload, p.pistons, p.path.len());
    let mut evaluate = |initial, start| -> Result<()> {
        let (result, n) = cycle(
            initial,
            start,
            config.max_strokes,
            config.max_states_per_layout,
        );
        counts.layouts += 1;
        counts.states_stored += n;
        match result {
            Outcome::Capped => counts.capped += 1,
            Outcome::Exhausted => counts.exhausted_within_bound += 1,
            Outcome::Witness(path) => {
                let w = Witness::new(initial, start, path);
                visit(&w)?;
                counts.cycles += 1;
                counts.all_stone_cycles += usize::from(w.sticky_payload == 0);
                counts.stone_frame_cycles += usize::from(w.sticky_frame == 0);
                if fewest.as_ref().is_none_or(|p| light(&w) < light(p)) {
                    fewest = Some(w.clone());
                }
                if smooth.as_ref().is_none_or(|p| covered(&w) < covered(p)) {
                    smooth = Some(w);
                }
            }
        }
        Ok(())
    };
    let row_count = config.rows.len();
    for low in [1, 2] {
        for &single in &config.single_stage_masks {
            for &double in &config.double_stage_masks {
                let drives = if low == 1 {
                    [single, double]
                } else {
                    [double, single]
                };
                for code in 0..row_count.pow(3) {
                    // Three independent rows, in configuration order.
                    let rows = [
                        code / (row_count * row_count),
                        code / row_count % row_count,
                        code % row_count,
                    ]
                    .map(|i| config.rows[i].as_str());
                    evaluate(layout(low, drives, rows), low * 2)?;
                }
            }
        }
    }
    let trace = |w: Option<Witness>| w.map(|p| p.replay(config.replays)).transpose();
    Ok(json!({
        "counts": counts,
        "fewest_pistons": trace(fewest)?,
        "least_exposed_glue": trace(smooth)?
    }))
}

fn run(config: &Config) -> Result<Value> {
    config.validate()?;
    let mut results = vec![];
    let mut common = None;
    for &[w, h, d] in &config.boxes {
        let b = [w, h, d];
        if w < WIDTH || h < LENGTH {
            results.push(json!({"box":b,"status":"no_vertical_lane","volume":w*h*d}));
            continue;
        }
        if common.is_none() {
            common = Some(search(config, |_| Ok(()))?);
        }
        let x = (w - WIDTH) / 2;
        let y = (h - LENGTH) / 2;
        results.push(json!({
            "box": b,
            "volume": w*h*d,
            "lane_origin": [x, y, 0],
            "status": "see_lane_search",
            "room_for_both_side_walls": x>0 && x+WIDTH<w,
            "outside_lane_cells": w*h*d-WIDTH*LENGTH
        }));
    }
    Ok(json!({
        "grammar": "vertical-sticky-trains-v1",
        "verification": "abstract_only_unverified",
        "config": config,
        "targets": results,
        "lane_search": common
    }))
}

fn main() -> Result<()> {
    let path = env::args()
        .nth(1)
        .context("usage: three-motion <config.json>")?;
    let config: Config = serde_json::from_str(&fs::read_to_string(path)?)?;
    let result = match env::args().nth(2) {
        Some(mode) if mode == "--ports" => {
            let dir = env::args()
                .nth(3)
                .context("expected a fresh directory after --ports")?;
            ports::analyze(&config, std::path::Path::new(&dir))?
        }
        None => run(&config)?,
        _ => anyhow::bail!("usage: three-motion <config.json> [--ports directory]"),
    };
    println!("{}", serde_json::to_string_pretty(&result)?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn standard() -> Config {
        serde_json::from_str(include_str!("../sub56.json")).unwrap()
    }

    #[test]
    fn bounded_search_requires_return_and_distinguishes_cap() {
        let g = layout(1, [2, 2], ["SLS", "SHS", "SHS"]);
        assert!(matches!(cycle(g, 2, 8, 1).0, Outcome::Capped));
        assert!(matches!(cycle(g, 2, 7, 4096).0, Outcome::Exhausted));
        let Outcome::Witness(path) = cycle(g, 2, 8, 4096).0 else {
            panic!("missing eight-stroke witness");
        };
        assert_eq!(path.len(), 8);
        let mut w = Witness::new(g, 2, path);
        assert!(w.replay(4).is_ok());
        // A closed aperture followed by an almost complete reset must fail.
        w.path.pop();
        assert!(w.replay(1).is_err());
    }

    #[test]
    fn invalid_inputs_and_no_fitting_lane() {
        let mut cfg = standard();
        cfg.boxes = vec![[5, 5, 2], [7, 7, 1]];
        let report = run(&cfg).unwrap();
        assert!(report["lane_search"].is_null());
        cfg.boxes = vec![[7, 8, 1]];
        assert!(cfg.validate().is_err());
        cfg = standard();
        cfg.rows.push("XYZ".into());
        assert!(cfg.validate().is_err());
        cfg = standard();
        cfg.single_stage_masks.push(0);
        assert!(cfg.validate().is_err());
    }

    #[test]
    fn reproduce_all_targets_and_traces() {
        let expected: Value = serde_json::from_str(include_str!("../results.json")).unwrap();
        let report = run(&standard()).unwrap();
        assert_eq!(report, expected);
        let c = &report["lane_search"]["counts"];
        assert_eq!(c["layouts"], 8232);
        assert_eq!(c["capped"], 0);
        assert_eq!(c["all_stone_cycles"], 0);
        assert_eq!(c["stone_frame_cycles"], 12);
    }
}
