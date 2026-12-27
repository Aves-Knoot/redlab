//! Realize a mechanical proposal with a family of roof paths. Wiring is
//! checked by placement with updates, not inferred from the path drawing.
use super::mechanics::Layout;
use crate::{
    protocol::{Pos, Protocol},
    simulate,
};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use tickwright_schematic::Schematic;
use tickwright_trace::{BlockState, Kind, Trace, Transform};

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq, PartialOrd, Ord)]
pub struct Route {
    pub drop_left: bool,
    pub drop_right: bool,
    pub lever: i32,
    pub delay: Option<(i32, u32)>,
}
pub fn routes() -> Vec<Route> {
    let mut paths = vec![];
    for drops in [3, 1, 2, 0] {
        let left = drops & 1 != 0;
        let right = drops & 2 != 0;
        for lever in i32::from(left)..6 - i32::from(right) {
            let route = Route {
                drop_left: left,
                drop_right: right,
                lever,
                delay: None,
            };
            paths.push(route);
            // A repeater faces the input, with its output toward the actuator.
            for x in 1..=4 {
                if x == lever {
                    continue;
                }
                for delay in 1..=3 {
                    paths.push(Route {
                        delay: Some((x, delay)),
                        ..route
                    });
                }
            }
        }
    }
    paths.sort_by_key(|p| p.delay.map_or(0, |(_, delay)| delay));
    paths
}

pub fn design(
    layout: &Layout,
    r: Route,
    floor: bool,
    interval: u32,
    cycles: u32,
) -> Result<(Schematic, Protocol)> {
    let h = layout.height() as i32;
    let base = i32::from(floor);
    let mut blocks = Vec::new();
    let mut put = |x, y, name: &str| -> Result<()> {
        blocks.push(([x, y, 0], BlockState::parse(name)?));
        Ok(())
    };
    let roof = base + h;
    let mut p = Protocol {
        name: format!("generated_2x{h}"),
        interval,
        cycles,
        construct: true,
        scaffold: !floor,
        warmup: 44,
        inputs: vec![[r.lever, roof + 1, 0]],
        on: vec![],
        off: vec![],
        before: vec![],
        steps: vec![],
    };
    for x in 0..6 {
        if floor {
            put(x, 0, "stone")?;
        }
        let drop = (x == 0 && r.drop_left) || (x == 5 && r.drop_right);
        if !drop {
            put(x, roof, "stone")?;
        }
        let y = roof + 1 - i32::from(drop);
        if x == r.lever {
            put(x, y, "lever[face=floor,facing=north,powered=false]")?;
        } else if let Some((slot, delay)) = r.delay
            && slot == x
        {
            let facing = if slot < r.lever { "east" } else { "west" };
            put(
                x,
                y,
                &format!("repeater[delay={delay},facing={facing},locked=false,powered=false]"),
            )?;
        } else {
            put(x, y, "redstone_wire[power=0]")?;
        }
    }
    for (side, (x, d, face)) in [(0, 1, "east"), (5, -1, "west")].into_iter().enumerate() {
        let arm = &layout.arms[side];
        for (i, tile) in arm.payload.iter().enumerate() {
            let y = i as i32 + base;
            let active = arm.actuators & (1 << i) != 0;
            let piston = format!("sticky_piston[extended=false,facing={face}]");
            put(x, y, if active { &piston } else { "stone" })?;
            put(x + d, y, tile.block())?;
            let cell = [x + 2 * d, y, 0];
            let rest = [x + d, y, 0];
            p.before.push((p.warmup, cell, "air".into()));
            for tick in interval - 1..=interval {
                p.on.extend([
                    (tick, cell, tile.block().into()),
                    (
                        tick,
                        rest,
                        if active {
                            format!("piston_head[type=sticky,facing={face}]")
                        } else {
                            "air".into()
                        },
                    ),
                ]);
                p.off.extend([
                    (tick, cell, "air".into()),
                    (tick, rest, tile.block().into()),
                ]);
                if active {
                    p.on.push((
                        tick,
                        [x, y, 0],
                        format!("sticky_piston[facing={face},extended=true]"),
                    ));
                    p.off.push((tick, [x, y, 0], piston.clone()));
                }
            }
        }
    }
    let s = Schematic::from_blocks([6, roof + 2, 1], blocks);
    Ok((s, p))
}

pub fn test(s: &Schematic, p: &Protocol, matrix: bool) -> Result<Option<Trace>> {
    let p = p.clone().checked(s)?;
    let mut f = p.prepare(s)?;
    let mut first = None;
    for origin in [[0, 100, 0], [15, 100, -1]]
        .into_iter()
        .take(if matrix { 2 } else { 1 })
    {
        f.origin = Some(origin);
        for t in Transform::all()
            .into_iter()
            .take(if matrix { 8 } else { 1 })
        {
            let trial = p.trial(&f, t)?;
            let tr = simulate(&trial)?;
            if !trial.score(&tr)?.passed() {
                return Ok(None);
            }
            if first.is_none() {
                first = Some(tr);
            }
        }
    }
    Ok(first)
}

/// Materialize dust state from the actual clicks, including up/down steps.
/// A ready build must match the construction for every later reset.
pub fn snapshot(s: &Schematic, p: &Protocol, tr: &Trace) -> Result<Schematic> {
    let mut blocks = Vec::new();
    for &(pos, _) in &s.blocks {
        let [x, y, z] = pos;
        let world = [x, y + i32::from(p.scaffold), z];
        let initial = tr
            .initial
            .iter()
            .find(|(a, b, c, _)| [*a, *b, *c] == world)
            .map(|b| b.3.as_str());
        let observed = tr
            .entries
            .iter()
            .rev()
            .find(|e| e.kind == Kind::Set && e.tick <= p.warmup && e.pos == world)
            .and_then(|e| e.state.as_deref())
            .or(initial)
            .context("missing placed block")?;
        let state = BlockState::parse(observed)?;
        ensure!(state.id == s.block(pos).id, "placement changed type");
        blocks.push((pos, state));
    }
    Ok(Schematic::from_blocks(s.size, blocks))
}

/// Lock the entire open reset including the wiring, all supports and levers.
pub fn require_reset(p: &mut Protocol, s: &Schematic) {
    for y in 0..s.size[1] {
        for x in 0..s.size[0] {
            let pos = [x, y, 0];
            p.off.push((p.interval, pos, s.block(pos).to_string()));
        }
    }
}
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct Timing {
    pub close_ticks: u32,
    pub open_ticks: u32,
    pub first_cycle_piston_events: Vec<(u32, Pos, String)>,
}
/// Last write in each half-cycle at any aperture cell. Check that the whole
/// aperture remains at its intended state from that tick onward. Game tick 1
/// includes the input action. This is a local metric, not a community record.
pub fn timing(tr: &Trace, p: &Protocol) -> Result<Timing> {
    let mut result = Timing {
        close_ticks: 0,
        open_ticks: 0,
        first_cycle_piston_events: vec![],
    };
    for half in 0..2 * p.cycles {
        let start = p.warmup + half * p.interval;
        let mut last = 0;
        for e in &tr.entries {
            if e.tick <= start || e.tick > start + p.interval {
                continue;
            }
            if e.kind == Kind::Set
                && (2..=3).contains(&e.pos[0])
                && (1..=tr_height(p)).contains(&e.pos[1])
                && e.pos[2] == 0
            {
                last = last.max(e.tick - start);
            }
            if half < 2 && e.kind == Kind::BlockEvent {
                let mut pos = e.pos;
                pos[1] -= i32::from(p.scaffold);
                result.first_cycle_piston_events.push((
                    e.tick - p.warmup,
                    pos,
                    e.detail.clone().unwrap_or_default(),
                ));
            }
        }
        ensure!(last > 0, "no observed aperture transition");
        if half % 2 == 0 {
            result.close_ticks = result.close_ticks.max(last);
        } else {
            result.open_ticks = result.open_ticks.max(last);
        }
    }
    Ok(result)
}
fn tr_height(p: &Protocol) -> i32 {
    (p.before.len() / 2) as i32
}
