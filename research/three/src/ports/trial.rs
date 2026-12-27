//! One-cycle dynamic check. A queued block event can fizzle, so count the
//! changes to piston bases and separately record unexpected queued addresses.
use super::*;
use std::collections::BTreeMap;
use tickwright_trace::{BlockState, FixtureSource, Kind, Transform};

#[derive(Default, Serialize)]
pub(super) struct Trial {
    pub(super) extra_queues: usize,
    pub(super) forbidden: usize,
    missed: usize,
    first_mismatch: Option<String>,
}

impl Trial {
    pub(super) fn ok(&self) -> bool {
        self.missed == 0 && self.forbidden == 0 && self.first_mismatch.is_none()
    }
}

fn is_extended(s: &str) -> bool {
    s.starts_with("minecraft:sticky_piston[") && s.contains("extended=true")
}

impl Sample {
    pub(super) fn trial(&self) -> Result<Trial> {
        let (mut layout, protocol, _) = self.design("port_trial", 1)?;
        let phases = protocol["steps"].as_array().unwrap();
        layout["ticks"] = json!(STEP * phases.len() as u32);
        layout["stimuli"] = Value::Array(
            phases
                .iter()
                .enumerate()
                .map(|(i, phase)| json!({"tick":1+i as u32*STEP,"action":"use","pos":phase[0][0]}))
                .collect(),
        );
        let fixture =
            FixtureSource::from_json(&layout.to_string())?.resolve(Transform::IDENTITY)?;
        let tr = tickwright_engine::run::run(&fixture, "26.3")?;
        ensure!(
            tr.unsupported.is_none() && tr.ticks == fixture.ticks,
            "unsupported or incomplete trace"
        );
        let mut states = tr
            .initial
            .iter()
            .map(|(x, y, z, s)| ([*x, *y, *z], s.as_str()))
            .collect::<BTreeMap<_, _>>();
        let mut entries = tr.entries.iter().peekable();
        let mut report = Trial::default();
        for (n, (phase, desired)) in phases
            .iter()
            .zip(frames(&self.w)?.iter().skip(1))
            .enumerate()
        {
            let site = self.w.path[n];
            let [x, y] = absolute(self.size, site);
            let target = [x, y, 0];
            let at = 1 + n as u32 * STEP;
            let mut fired = false;
            while let Some(event) = entries.next_if(|e| e.tick < at + STEP) {
                if event.kind == Kind::BlockEventQueued && event.pos != target {
                    report.extra_queues += 1;
                }
                if event.kind != Kind::Set {
                    continue;
                }
                let new = event.state.as_deref().context("missing block state")?;
                let old = states.insert(event.pos, new).unwrap_or("minecraft:air");
                if is_extended(new) != is_extended(old) {
                    if fired
                        || event.pos != target
                        || event.tick != at
                        || is_extended(new) != extended(desired[site])
                    {
                        report.forbidden += 1;
                    } else {
                        fired = true;
                    }
                }
            }
            report.missed += usize::from(!fired);
            for check in phase[1].as_array().unwrap() {
                let pos: [i32; 3] = serde_json::from_value(check[1].clone())?;
                let expected = BlockState::parse(check[2].as_str().unwrap())?;
                let got = BlockState::parse(states.get(&pos).unwrap_or(&"air"))?;
                if (expected.id != got.id
                    || expected
                        .props
                        .iter()
                        .any(|(k, v)| got.props.get(k) != Some(v)))
                    && report.first_mismatch.is_none()
                {
                    report.first_mismatch = Some(format!(
                        "tick {} at {pos:?} expected {expected}, got {got}",
                        at + STEP - 1
                    ));
                }
            }
        }
        Ok(report)
    }
}
