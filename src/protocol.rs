use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use tickwright_schematic::Schematic;
use tickwright_trace::{
    Action, BlockState, FixtureSource, Kind, ResolvedFixture, Stimulus, Trace, Transform,
};
pub type Pos = [i32; 3];
pub type Step = (Vec<Pos>, Vec<Check>);
pub type Check = (u32, Pos, String);

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Protocol {
    pub name: String,
    pub inputs: Vec<Pos>,
    pub cycles: u32,
    pub interval: u32,
    pub on: Vec<Check>,
    pub off: Vec<Check>,
    #[serde(default)]
    pub before: Vec<Check>,
    #[serde(default)]
    pub warmup: u32,
    #[serde(default)]
    pub construct: bool,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub steps: Vec<Step>,
    #[serde(default)]
    pub scaffold: bool,
}
pub struct Trial {
    pub fixture: ResolvedFixture,
    expected: Vec<(u32, Pos, BlockState)>,
    scaffold_until: Option<u32>,
}
#[derive(Debug, Serialize)]
pub struct Score {
    pub matched: usize,
    pub total: usize,
    pub first_failure: Option<String>,
}
impl Score {
    pub fn passed(&self) -> bool {
        self.matched == self.total && self.total > 0 && self.first_failure.is_none()
    }
}
impl Protocol {
    fn phases(&self) -> usize {
        if self.steps.is_empty() {
            2
        } else {
            self.steps.len()
        }
    }
    fn phase(&self, index: usize) -> (&[Pos], &[Check]) {
        if self.steps.is_empty() {
            (
                &self.inputs,
                if index.is_multiple_of(2) {
                    &self.on
                } else {
                    &self.off
                },
            )
        } else {
            let (inputs, checks) = &self.steps[index % self.steps.len()];
            (inputs, checks)
        }
    }
    fn in_fixture(&self, [x, y, z]: Pos) -> Pos {
        [x, y + i32::from(self.scaffold), z]
    }
    /// Add construction checks on a private copy of the user protocol.
    pub fn checked(mut self, s: &Schematic) -> Result<Self> {
        if !self.construct {
            return Ok(self);
        }
        ensure!(
            s.size.iter().all(|n| (1..=64).contains(n)) && s.size.iter().product::<i32>() <= 4096,
            "construction box too large"
        );
        for x in 0..s.size[0] {
            for y in 0..s.size[1] {
                for z in 0..s.size[2] {
                    let pos = [x, y, z];
                    self.before
                        .push((self.warmup, pos, s.block(pos).to_string()));
                }
            }
        }
        Ok(self)
    }
    pub fn prepare(&self, s: &Schematic) -> Result<FixtureSource> {
        ensure!(
            (1..=128).contains(&self.cycles)
                && (1..=256).contains(&self.interval)
                && self.warmup <= 1024,
            "invalid test duration"
        );
        ensure!(
            !self.inputs.is_empty()
                && self.phases() <= 128
                && (if self.steps.is_empty() {
                    !self.on.is_empty() && !self.off.is_empty()
                } else {
                    self.on.is_empty()
                        && self.off.is_empty()
                        && self.steps.iter().any(|(uses, _)| !uses.is_empty())
                        && self.steps.iter().all(|(uses, checks)| {
                            !checks.is_empty()
                                && uses
                                    .iter()
                                    .enumerate()
                                    .all(|(i, p)| self.inputs.contains(p) && !uses[..i].contains(p))
                        })
                }),
            "missing input or checks"
        );
        ensure!(s.entities.is_empty(), "unsupported entities");
        ensure!(
            self.name.len() <= 64
                && !self.name.is_empty()
                && self
                    .name
                    .bytes()
                    .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == b'_'),
            "invalid test name"
        );
        ensure!(
            !self.scaffold || self.construct,
            "temporary scaffold requires item placement"
        );
        let ticks = self.warmup + self.cycles * self.phases() as u32 * self.interval;
        ensure!(ticks <= 4096, "test exceeds tick budget");
        ensure!(
            s.size.iter().all(|n| (1..=64).contains(n)),
            "unsupported dimensions"
        );
        for (i, p) in self.inputs.iter().enumerate() {
            let b = s.block(*p);
            ensure!(
                b.id == "minecraft:lever"
                    && b.get("powered") != Some("true")
                    && !self.inputs[..i].contains(p),
                "expected unique unpowered lever at {p:?}"
            );
        }
        let mut f = if self.construct {
            let (base, clicks) = if self.scaffold {
                crate::construction::on_scaffold(s, self.warmup)?
            } else {
                crate::construction::place(s, self.warmup)?
            };
            let mut f = base.to_fixture(&self.name, ticks)?;
            f.stimuli = clicks;
            f
        } else {
            s.to_fixture(&self.name, ticks)?
        };
        for step in 0..self.cycles * self.phases() as u32 {
            for &pos in self.phase(step as usize).0 {
                f.stimuli.push(Stimulus {
                    tick: self.warmup + step * self.interval + 1,
                    action: Action::Use,
                    pos: self.in_fixture(pos),
                    state: None,
                    quiet: false,
                    discard_contents: false,
                    page: None,
                    time: None,
                    place: None,
                    summon: None,
                });
            }
        }
        Ok(f)
    }
    pub fn trial(&self, f: &FixtureSource, t: Transform) -> Result<Trial> {
        let size = f.size();
        let mut expected = vec![];
        if self.scaffold {
            for x in 0..size[0] {
                for z in 0..size[2] {
                    expected.push((self.warmup, t.pos([x, 0, z], size), BlockState::air()));
                }
            }
        }
        let limits = [size[0], size[1] - i32::from(self.scaffold), size[2]];
        let mut add = |checks: &[Check], start: u32, limit: u32| -> Result<()> {
            for (delay, p, state) in checks {
                ensure!(
                    (1..=limit).contains(delay)
                        && p.iter().zip(limits).all(|(&v, n)| v >= 0 && v < n),
                    "check outside test window or geometry"
                );
                expected.push((
                    start + delay,
                    t.pos(self.in_fixture(*p), size),
                    t.state(&BlockState::parse(state)?),
                ));
            }
            Ok(())
        };
        add(&self.before, 0, self.warmup)?;
        for step in 0..self.cycles * self.phases() as u32 {
            add(
                self.phase(step as usize).1,
                self.warmup + step * self.interval,
                self.interval,
            )?;
        }
        expected.sort_by_key(|c| c.0);
        Ok(Trial {
            fixture: f.resolve(t)?,
            expected,
            scaffold_until: self.scaffold.then_some(self.warmup),
        })
    }
}
impl Trial {
    pub fn score(&self, tr: &Trace) -> Result<Score> {
        ensure!(
            tr.unsupported.is_none()
                && tr.ticks == self.fixture.ticks
                && tr.origin == self.fixture.origin
                && tr.fixture == self.fixture.id
                && tr.mc_version == crate::MC,
            "unsupported, incomplete or mismatched trace"
        );
        let mut blocks: BTreeMap<_, _> = tr
            .initial
            .iter()
            .map(|(x, y, z, s)| ([*x, *y, *z], s.as_str()))
            .collect();
        let mut events = tr.entries.iter().filter(|e| e.kind == Kind::Set).peekable();
        let mut score = Score {
            matched: 0,
            total: self.expected.len(),
            first_failure: None,
        };
        for (tick, pos, want) in &self.expected {
            while events.peek().is_some_and(|e| e.tick <= *tick) {
                let e = events.next().unwrap();
                blocks.insert(e.pos, e.state.as_deref().context("missing block state")?);
            }
            let got = BlockState::parse(blocks.get(pos).unwrap_or(&"air"))?;
            if got.id == want.id && want.props.iter().all(|(k, v)| got.props.get(k) == Some(v)) {
                score.matched += 1;
            } else if score.first_failure.is_none() {
                score.first_failure =
                    Some(format!("tick {tick}, {pos:?}: expected {want}, got {got}"));
            }
        }
        // A moving support can leave the declared box and return before the
        // next sample. Inspect actual writes, including those after the last
        // sample. Neighbor notifications alone do not count as occupancy.
        for e in tr.entries.iter().filter(|e| e.kind == Kind::Set) {
            let outside = e
                .pos
                .iter()
                .zip(self.fixture.size)
                .any(|(&v, n)| v < 0 || v >= n)
                || (e.pos[1] == 0 && self.scaffold_until.is_some_and(|end| e.tick > end));
            if outside
                && e.state
                    .as_deref()
                    .is_none_or(|s| !matches!(s, "minecraft:air" | "air"))
            {
                score.first_failure = Some(format!(
                    "tick {}, {:?}: block outside operating box",
                    e.tick, e.pos
                ));
                break;
            }
        }
        Ok(score)
    }
}
