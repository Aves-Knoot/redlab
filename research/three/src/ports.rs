//! Find disjoint lever/support pairs for each scheduled actuator address.
//! Static screens are hypotheses. Replay a concrete plan with Tickwright.
use super::*;
use std::{collections::BTreeSet, path::Path};

const STEP: u32 = 6;
type Cell = [i32; 2];
type Size = [usize; 3];

#[derive(Copy, Clone, Serialize, Debug)]
struct Pair {
    lever: Cell,
    support: Cell,
}

fn direction(block: u8) -> i32 {
    match block {
        b'^' | b'U' => 1,
        b'v' | b'D' => -1,
        _ => 0,
    }
}

fn extended(block: u8) -> bool {
    matches!(block, b'U' | b'D')
}

fn absolute([w, h, _]: Size, i: usize) -> Cell {
    [
        ((w - WIDTH) / 2 + i % WIDTH) as i32,
        ((h - LENGTH) / 2 + i / WIDTH) as i32,
    ]
}

#[derive(Copy, Clone, PartialEq, Eq, PartialOrd, Ord, Debug)]
enum Screen {
    Direct,
    Settled,
    Immediate,
}

impl Pair {
    fn signal(self, [x, y]: Cell, facing: i32, qc: bool) -> bool {
        [self.lever, self.support].iter().any(|&[a, b]| {
            let dx = (a - x).abs();
            let dy = b - y;
            (dx + dy.abs() == 1 && dy != facing)
                || (qc && ((dx == 1 && dy == 1) || (dx == 0 && dy == 2)))
        })
    }

    fn screen(self, size: Size, site: usize, frames: &[Grid]) -> Option<Screen> {
        let mut level = Screen::Immediate;
        for pair in frames.windows(2) {
            let (before, after) = (&pair[0], &pair[1]);
            if !extended(after[site]) {
                continue;
            }
            if !self.signal(absolute(size, site), direction(after[site]), false) {
                return None;
            }
            // Test this source against every other base. OR-composition is
            // exact for these lever/support pairs and this static signal model.
            for (i, &block) in after.iter().enumerate() {
                if extended(block) {
                    continue;
                }
                let p = absolute(size, i);
                if direction(block) != 0 {
                    if self.signal(p, direction(block), false) {
                        return None;
                    }
                    if self.signal(p, direction(block), true) {
                        level = Screen::Direct;
                    }
                }
                if direction(before[i]) != 0 && self.signal(p, direction(before[i]), true) {
                    level = level.min(Screen::Settled);
                }
            }
        }
        Some(level)
    }

    fn lever_state(self, on: bool) -> String {
        let [x, y] = self.lever;
        let [a, b] = self.support;
        let (face, facing) = match (x - a, y - b) {
            (1, 0) => ("wall", "east"),
            (-1, 0) => ("wall", "west"),
            (0, 1) => ("floor", "north"),
            (0, -1) => ("ceiling", "north"),
            _ => unreachable!(),
        };
        format!("lever[face={face},facing={facing},powered={on}]")
    }
}

fn frames(w: &Witness) -> Result<Vec<Grid>> {
    let mut grid = w.initial;
    let mut list = vec![grid];
    let mut shut = false;
    for &i in &w.path {
        let next = toggle(grid, i).context("action failed")?;
        for j in 0..grid.len() {
            ensure!(
                extended(next[j]) == (extended(grid[j]) ^ (j == i)),
                "unexpected actuator state change"
            );
        }
        grid = next;
        shut |= closed(&grid, w.start);
        list.push(grid);
    }
    ensure!(shut && grid == w.initial, "path failed to close and reset");
    Ok(list)
}

type Options = Vec<(usize, Vec<(Pair, Screen)>)>;
type Plan = Vec<(usize, Pair)>;

fn options(size: Size, frames: &[Grid], path: &[usize]) -> Options {
    let [width, height, _] = size;
    let mut free = BTreeSet::new();
    for x in 0..width as i32 {
        for y in 0..height as i32 {
            free.insert([x, y]);
        }
    }
    for i in 0..WIDTH * LENGTH {
        if frames.iter().any(|g| g[i] != b'.') {
            free.remove(&absolute(size, i));
        }
    }
    let sites = path.iter().copied().collect::<BTreeSet<_>>();
    let mut choices = sites
        .into_iter()
        .map(|site| (site, vec![]))
        .collect::<Options>();
    for &[x, y] in &free {
        for support in [[x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]] {
            if !free.contains(&support) {
                continue;
            }
            let p = Pair {
                lever: [x, y],
                support,
            };
            for (site, opts) in &mut choices {
                if let Some(level) = p.screen(size, *site, frames) {
                    opts.push((p, level));
                }
            }
        }
    }
    choices
}

// This is an exact finite disjoint-pair search, not a controller synthesizer.
fn assign(options: &Options, min: Screen, chosen: &mut Plan) -> bool {
    if chosen.len() == options.len() {
        return true;
    }
    let (site, domain) = &options[chosen.len()];
    for &(p, level) in domain {
        if level < min
            || chosen.iter().any(|(_, q)| {
                [p.lever, p.support]
                    .iter()
                    .any(|&s| s == q.lever || s == q.support)
            })
        {
            continue;
        }
        chosen.push((*site, p));
        if assign(options, min, chosen) {
            return true;
        }
        chosen.pop();
    }
    false
}

#[derive(Serialize, Default)]
struct Counts {
    legal_replays: usize,
    direct: usize,
    settled: usize,
    immediate: usize,
    stone_frame_settled: usize,
    simulated_pass: usize,
    simulated_fail: usize,
    settled_pass: usize,
    queued_extra_address: usize,
    forbidden_strokes: usize,
}

#[derive(Clone)]
struct Sample {
    w: Witness,
    size: Size,
    plan: Plan,
}

fn block(b: u8) -> &'static str {
    match b {
        b'.' => "air",
        b'S' => "stone",
        b'L' => "slime_block",
        b'H' => "honey_block",
        b'^' => "sticky_piston[extended=false,facing=up]",
        b'v' => "sticky_piston[extended=false,facing=down]",
        b'U' => "sticky_piston[extended=true,facing=up]",
        b'D' => "sticky_piston[extended=true,facing=down]",
        b'*' => "piston_head[type=sticky]",
        _ => unreachable!(),
    }
}

impl Sample {
    fn design(&self, name: &str, cycles: usize) -> Result<(Value, Value, Value)> {
        let [width, height, _] = self.size;
        let mut rows = vec![vec![b'.'; width]; height];
        let mut palette = json!({});
        let mut inputs = vec![];
        let p3 = |[x, y]: Cell| [x, y, 0];
        for (i, &b) in self.w.initial.iter().enumerate() {
            if b == b'.' {
                continue;
            }
            let [x, y] = absolute(self.size, i);
            rows[y as usize][x as usize] = b;
            palette[(b as char).to_string()] = json!(block(b));
        }
        for (n, (_, p)) in self.plan.iter().enumerate() {
            let [x, y] = p.lever;
            // Keep control symbols distinct from the downward base 'v'.
            let code = *b"abcdefghijklmnopqrstuwxyz0123456789"
                .get(n)
                .context("too many controls")?;
            rows[y as usize][x as usize] = code;
            palette[(code as char).to_string()] = json!(p.lever_state(false));
            let [x, y] = p.support;
            rows[y as usize][x as usize] = b'X';
            palette["X"] = json!("obsidian");
            inputs.push(p3(p.lever));
        }
        let layers = rows
            .into_iter()
            .map(|row| [String::from_utf8(row).unwrap()])
            .collect::<Vec<_>>();
        let layout = json!({"name":name,"description":"Generated independent multi-lever diagnostic","ticks":1,"layers":layers,"palette":palette,"stimuli":[]});
        let mut steps = vec![];
        let mut schedule = vec![];
        for (n, (&site, g)) in self
            .w
            .path
            .iter()
            .zip(frames(&self.w)?.iter().skip(1))
            .enumerate()
        {
            let actuator = self.plan.iter().find(|(s, _)| *s == site).unwrap().1;
            let mut expected = vec![vec![String::from("air"); width]; height];
            for (i, &b) in g.iter().enumerate() {
                let [x, y] = absolute(self.size, i);
                expected[y as usize][x as usize] = block(b).to_owned();
            }
            for &(s, p) in &self.plan {
                let [x, y] = p.lever;
                expected[y as usize][x as usize] = p.lever_state(extended(g[s]));
                let [x, y] = p.support;
                expected[y as usize][x as usize] = String::from("obsidian");
            }
            let mut checks = vec![];
            for (y, row) in expected.iter().enumerate() {
                for (x, state) in row.iter().enumerate() {
                    checks.push(json!([STEP, [x, y, 0], state]));
                }
            }
            steps.push(json!([[p3(actuator.lever)], checks]));
            schedule.push(
                json!({"tick":1+n as u32*STEP,"base":absolute(self.size,site),
                "power":extended(g[site]),"lever":actuator.lever,"support":actuator.support,
                "closed":closed(g,self.w.start)}),
            );
        }
        let protocol = json!({"name":name,"inputs":inputs,"interval":STEP,"cycles":cycles,"on":[],"off":[],"steps":steps});
        Ok((
            layout,
            protocol,
            json!({
                "size": self.size,
                "initial_rows": diagram(&self.w.initial),
                "aperture": absolute(self.size,WIDTH*self.w.start),
                "sequence": schedule
            }),
        ))
    }

    fn files(&self, name: &str, cycles: usize, dir: &Path) -> Result<Value> {
        let (layout, protocol, mut info) = self.design(name, cycles)?;
        info["trial"] = serde_json::to_value(self.trial()?)?;
        fs::write(
            dir.join(format!("{name}.json")),
            serde_json::to_vec_pretty(&layout)?,
        )?;
        fs::write(
            dir.join(format!("{name}.protocol.json")),
            serde_json::to_vec(&protocol)?,
        )?;
        Ok(info)
    }
}

mod trial;

pub(super) fn analyze(config: &Config, dir: &Path) -> Result<Value> {
    config.validate()?;
    ensure!(
        config.replays * config.max_strokes * STEP as usize <= 4096,
        "protocol over 4096 ticks"
    );
    let sizes = config
        .boxes
        .iter()
        .copied()
        .filter(|&[x, y, z]| x >= WIDTH && y >= LENGTH && z == 1)
        .collect::<Vec<_>>();
    let mut counts = sizes.iter().map(|_| Counts::default()).collect::<Vec<_>>();
    let mut representatives = [None, None, None, None];
    let mut replayed = 0;
    let mut failure = None;
    let mut no_ports = None;
    let mut any_direct = 0;
    let mut any_settled = 0;
    let mut any_passing = 0;
    let summary = search(config, |w| {
        let f = frames(w)?;
        replayed += 1;
        let mut reachable = false;
        let mut settled = false;
        let mut pass = false;
        for (&size, c) in sizes.iter().zip(&mut counts) {
            c.legal_replays += 1;
            let opts = options(size, &f, &w.path);
            let mut plan = vec![];
            let level = [Screen::Immediate, Screen::Settled, Screen::Direct]
                .into_iter()
                .find(|&s| assign(&opts, s, &mut plan));
            let Some(level) = level else {
                if no_ports.is_none() {
                    let domains = opts
                        .iter()
                        .map(|(i, domain)| {
                            json!({
                                "address":absolute(size,*i),"possible_pairs":domain.len()
                            })
                        })
                        .collect::<Vec<_>>();
                    no_ports = Some(
                        json!({"box":size,"rows":diagram(&w.initial),"domains":domains,
                        "stroke_sites":w.path.iter().map(|&i|absolute(size,i)).collect::<Vec<_>>() }),
                    );
                }
                continue;
            };
            reachable = true;
            settled |= level >= Screen::Settled;
            c.direct += 1;
            c.settled += usize::from(level >= Screen::Settled);
            c.immediate += usize::from(level == Screen::Immediate);
            c.stone_frame_settled += usize::from(level >= Screen::Settled && w.sticky_frame == 0);
            let sample = Sample {
                w: w.clone(),
                size,
                plan: plan.clone(),
            };
            let actual = sample.trial()?;
            c.queued_extra_address += usize::from(actual.extra_queues > 0);
            c.forbidden_strokes += actual.forbidden;
            if actual.ok() {
                pass = true;
                c.simulated_pass += 1;
                c.settled_pass += usize::from(level >= Screen::Settled);
            } else {
                c.simulated_fail += 1;
                if failure.is_none() {
                    failure = Some(sample);
                }
                continue;
            }
            let idx = match level {
                Screen::Immediate => 0,
                Screen::Settled => 1,
                Screen::Direct => 2,
            };
            let mut maybe = |n: usize| {
                let rank = |s: Size, w: &Witness| {
                    (
                        w.pistons,
                        w.path.len(),
                        w.sticky_payload,
                        s.iter().product::<usize>(),
                    )
                };
                if representatives[n]
                    .as_ref()
                    .is_none_or(|old: &Sample| rank(size, w) < rank(old.size, &old.w))
                {
                    representatives[n] = Some(Sample {
                        w: w.clone(),
                        size,
                        plan: plan.clone(),
                    });
                }
            };
            maybe(idx);
            if level >= Screen::Settled && w.sticky_frame == 0 {
                maybe(3);
            }
        }
        any_direct += usize::from(reachable);
        any_settled += usize::from(settled);
        any_passing += usize::from(pass);
        Ok(())
    })?;
    fs::create_dir(dir)?;
    let mut samples = json!({});
    if let Some(negative) = failure {
        samples["failed"] = negative.files("failed", config.replays, dir)?;
    }
    if let Some(rig) = &representatives[2] {
        // Interchange one switch and its support. Preserve the two
        // electrically active cells, change the update order.
        for i in 0..rig.plan.len() {
            let mut swapped = rig.clone();
            let pair = &mut swapped.plan[i].1;
            std::mem::swap(&mut pair.lever, &mut pair.support);
            if !swapped.trial()?.ok() {
                samples["swapped"] = swapped.files("swapped", config.replays, dir)?;
                break;
            }
        }
    }
    for (name, sample) in ["immediate", "settled", "direct", "stone_frame"]
        .into_iter()
        .zip(representatives)
    {
        if let Some(s) = sample {
            samples[name] = s.files(name, config.replays, dir)?;
        }
    }
    let targets = sizes
        .iter()
        .zip(counts)
        .map(|(size, c)| json!({"box":size,"counts":c}))
        .collect::<Vec<_>>();
    let report = json!({
        "model":"independent_obsidian_levers_v1","config":config,
        "proposed":summary["counts"]["cycles"],"replayed":replayed,
        "ticks_per_stroke":STEP,"boxes_with_planar_lane":targets,"examples":samples,
        "layouts_in_any_box":{"direct":any_direct,"settled":any_settled,"simulated_pass":any_passing},
        "no_assignment":no_ports,"single_input_wired":0,"vanilla_trials_this_run":0
    });
    fs::write(dir.join("power.json"), serde_json::to_vec_pretty(&report)?)?;
    Ok(report)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn qc_is_above_the_base_and_contact_excludes_the_face() {
        let p = Pair {
            lever: [1, 2],
            support: [2, 2],
        };
        assert!(p.signal([0, 2], 1, false));
        assert!(!p.signal([1, 1], 1, false));
        assert!(p.signal([1, 1], -1, false));
        assert!(!p.signal([0, 1], 1, false));
        assert!(p.signal([0, 1], 1, true));
        assert!(p.signal([1, 0], 1, true));
        assert!(!p.signal([0, 3], -1, true));
    }

    #[test]
    fn lever_and_support_order_can_change_the_outcome() -> Result<()> {
        let initial = layout(2, [1, 2], ["LLL", "SSS", "SLS"]);
        let Outcome::Witness(path) = cycle(initial, 4, 12, 4096).0 else {
            panic!("missing witness")
        };
        let w = Witness::new(initial, 4, path);
        let size = [5, 10, 1];
        let choices = options(size, &frames(&w)?, &w.path);
        let mut plan = vec![];
        assert!(!assign(&choices, Screen::Settled, &mut plan));
        assert!(assign(&choices, Screen::Direct, &mut plan));
        let mut rig = Sample { w, size, plan };
        let valid = rig.trial()?;
        assert!(valid.ok() && valid.extra_queues > 0);
        let pair = &mut rig.plan[0].1;
        std::mem::swap(&mut pair.lever, &mut pair.support);
        let invalid = rig.trial()?;
        assert!(!invalid.ok() && invalid.forbidden > 0);
        Ok(())
    }

    #[test]
    fn static_screen_does_not_erase_a_working_relocation() -> Result<()> {
        let initial = layout(1, [2, 1], ["SLS", "SSS", "LLL"]);
        let Outcome::Witness(path) = cycle(initial, 2, 12, 4096).0 else {
            panic!("missing witness")
        };
        let w = Witness::new(initial, 2, path);
        let size = [5, 10, 1];
        let choices = options(size, &frames(&w)?, &w.path);
        let mut plan = vec![];
        assert!(!assign(&choices, Screen::Immediate, &mut plan));
        assert!(assign(&choices, Screen::Settled, &mut plan));
        let rig = Sample { w, size, plan };
        assert!(rig.trial()?.ok());
        Ok(())
    }

    #[test]
    fn published_controls_need_horizontal_actuation_and_pre_extension() {
        for (layout, expected) in [
            (
                include_str!("../../../records/redstonepedia/56/layout.json"),
                5,
            ),
            (
                include_str!("../../../records/redstonepedia/63/layout.json"),
                6,
            ),
        ] {
            let d: Value = serde_json::from_str(layout).unwrap();
            let mut horizontal = 0;
            let mut pre_extended = 0;
            for layer in d["layers"].as_array().unwrap() {
                for c in layer[0].as_str().unwrap().chars().filter(|&c| c != '.') {
                    let b = d["palette"][c.to_string()].as_str().unwrap();
                    if b.contains("piston[") {
                        horizontal +=
                            usize::from(b.contains("facing=east") || b.contains("facing=west"));
                        pre_extended += usize::from(b.contains("extended=true"));
                    }
                }
            }
            assert_eq!((horizontal, pre_extended), (expected, 3));
        }
    }
}
