use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use tickwright_schematic::Schematic;
use tickwright_trace::{
    Action, BlockState, FixtureSource, Kind, ResolvedFixture, Stimulus, Trace, Transform,
};
pub type Pos = [i32; 3];
type Check = (u32, Pos, String);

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
}
pub struct Trial {
    pub fixture: ResolvedFixture,
    expected: Vec<(u32, Pos, BlockState)>,
}
#[derive(Debug, Serialize)]
pub struct Score {
    pub matched: usize,
    pub total: usize,
    pub first_failure: Option<String>,
}
impl Score {
    pub fn passed(&self) -> bool {
        self.matched == self.total && self.total > 0
    }
}
impl Protocol {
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
                && self.warmup <= 256,
            "invalid test duration"
        );
        ensure!(
            !self.inputs.is_empty() && !self.on.is_empty() && !self.off.is_empty(),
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
        let ticks = self.warmup + self.cycles * 2 * self.interval;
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
            let (base, clicks) = crate::construction::place(s, self.warmup)?;
            let mut f = base.to_fixture(&self.name, ticks)?;
            f.stimuli = clicks;
            f
        } else {
            s.to_fixture(&self.name, ticks)?
        };
        for step in 0..self.cycles * 2 {
            for &pos in &self.inputs {
                f.stimuli.push(Stimulus {
                    tick: self.warmup + step * self.interval + 1,
                    action: Action::Use,
                    pos,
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
        let mut add = |checks: &[Check], start: u32, limit: u32| -> Result<()> {
            for (delay, p, state) in checks {
                ensure!(
                    (1..=limit).contains(delay)
                        && p.iter().zip(size).all(|(&v, n)| v >= 0 && v < n),
                    "check outside test window or geometry"
                );
                expected.push((
                    start + delay,
                    t.pos(*p, size),
                    t.state(&BlockState::parse(state)?),
                ));
            }
            Ok(())
        };
        add(&self.before, 0, self.warmup)?;
        for step in 0..self.cycles * 2 {
            add(
                if step % 2 == 0 { &self.on } else { &self.off },
                self.warmup + step * self.interval,
                self.interval,
            )?;
        }
        expected.sort_by_key(|c| c.0);
        Ok(Trial {
            fixture: f.resolve(t)?,
            expected,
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
        Ok(score)
    }
}
