//! Screen repeatable pulse timings on the 9x11x1 three-switch prototype.
//! All signals are externally scheduled. No controller is synthesized here.
use std::{collections::BTreeMap, fs, thread};
use tickwright_engine::{Level, Pos, Rules, blocks, level::flags};
use tickwright_schematic::Schematic;
use tickwright_trace::{FixtureSource, Transform};
type Job = [usize; 8];
fn pulses([width, lead, short, wing, hold, delay, late, tail]: Job) -> [Vec<(usize, usize)>; 2] {
    let a = vec![
        (0, 2),
        (lead, 1),
        (lead + short, 1),
        (width, 2),
        (wing, 0),
        (hold, 1),
    ];
    let mut b = vec![
        (0, 0),
        (0, 1),
        (delay, 2),
        (delay + lead, 1),
        (delay + lead + late, 1),
        (delay + width, 2),
    ];
    if tail > 0 {
        b.extend([(delay + hold, 1), (delay + hold + tail, 1)])
    }
    [a, b]
}
fn evaluate(s: &Schematic, job: Job) -> usize {
    let mut w = Level::new(Rules::for_version("26.3").unwrap());
    let mut initial = Vec::new();
    let stone = w.reg.parse("minecraft:stone").unwrap();
    for ([x, y, z], v) in &s.blocks {
        let p = Pos::new(*x, *y, *z);
        let st = w.reg.parse(&v.to_string()).unwrap();
        w.set_block(
            p,
            st,
            flags::CLIENTS
                | flags::KNOWN_SHAPE
                | flags::SUPPRESS_DROPS
                | flags::SKIP_ON_PLACE
                | flags::SKIP_BLOCK_ENTITY_SIDEEFFECTS,
        );
        initial.push((p, st));
    }
    let exact = |w: &Level| {
        w.non_air().count() == initial.len() && initial.iter().all(|&(p, v)| w.get(p) == v)
    };
    for &(p, st) in &initial {
        w.neighbor_changed(p, w.block(st));
    }
    for _ in 0..4 {
        w.tick();
    }
    assert!(exact(&w));
    let lever = [Pos::new(0, 6, 0), Pos::new(5, 8, 0), Pos::new(4, 10, 0)];
    let mut times = pulses(job);
    for events in &mut times {
        events.sort_by_key(|e| e.0);
    }
    for edge in 0..4 {
        let events = &times[edge % 2];
        for t in 0..48 {
            for &(at, i) in events {
                if t == at {
                    let p = lever[i];
                    let st = w.get(p);
                    if w.kind(st) != blocks::Kind::Lever {
                        return edge;
                    }
                    blocks::use_without_item(&mut w, p, st);
                }
            }
            w.tick();
            if w.unsupported.is_some() {
                return 5;
            }
        }
        let ok = if edge % 2 == 0 {
            (3..=5).all(|x| (4..=6).all(|y| w.get(Pos::new(x, y, 0)) == stone))
        } else {
            exact(&w)
        };
        if !ok || !w.pending_block_ticks().is_empty() {
            return edge;
        }
    }
    4
}
fn main() -> anyhow::Result<()> {
    let path = std::env::args()
        .nth(1)
        .ok_or_else(|| anyhow::anyhow!("expected a fresh output directory"))?;
    fs::create_dir(&path)?;
    let f =
        FixtureSource::from_json(&fs::read_to_string("research/folded/three/layout.json").unwrap())
            .unwrap();
    let s = Schematic::from_fixture(&f.resolve(Transform::IDENTITY).unwrap()).unwrap();
    let mut jobs = vec![];
    for width in (6..=14).step_by(2) {
        for lead in [2, 4, 6] {
            for short in [1, 2] {
                for wing in (8..=20).step_by(2) {
                    for hold in (10..=24).step_by(2) {
                        for delay in (0..=12).step_by(2) {
                            for late in [2, 4, 6] {
                                for tail in [0, 2, 4, 6] {
                                    if lead + late >= width
                                        || lead + short >= width
                                        || hold <= width
                                    {
                                        continue;
                                    }
                                    jobs.push([width, lead, short, wing, hold, delay, late, tail]);
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    eprintln!("{} jobs", jobs.len());
    let mut full = BTreeMap::<usize, usize>::new();
    let mut regular = Vec::new();
    let mut tails = BTreeMap::<usize, usize>::new();
    for (n, chunk) in jobs.chunks(2048).enumerate() {
        let name = format!("{path}/{n}.json");
        if std::path::Path::new(&format!("{path}/STOP")).exists() {
            anyhow::bail!("stopped before batch {n}");
        }
        let mut totals = BTreeMap::new();
        let mut wins = vec![];
        thread::scope(|scope| {
            let mut threads = vec![];
            for batch in chunk.chunks(342) {
                let s = &s;
                threads.push(scope.spawn(move || {
                    batch
                        .iter()
                        .map(|&job| (job, evaluate(s, job)))
                        .collect::<Vec<_>>()
                }));
            }
            for t in threads {
                for (job, edges) in t.join().unwrap() {
                    *totals.entry(edges).or_insert(0) += 1;
                    if edges == 4 {
                        wins.push(job);
                    }
                }
            }
        });
        for (&k, &v) in &totals {
            *full.entry(k).or_default() += v;
        }
        for &j in &wins {
            let [width, lead, short, wing, hold, delay, late, tail] = j;
            *tails.entry(tail).or_default() += 1;
            if short == 2
                && late == 2
                && tail == 2
                && width == wing
                && width == delay
                && hold == width + lead
            {
                regular.push(j);
            }
        }
        fs::write(&name, serde_json::to_string(&(&totals, &wins))?)?;
        eprintln!("{n} {totals:?} {:?}", wins.first());
    }

    let summary =
        serde_json::json!({"jobs":jobs.len(),"edges":full,"tail":tails,"regular":regular});
    fs::write(
        format!("{path}/summary.json"),
        serde_json::to_string_pretty(&summary)?,
    )?;
    println!("{summary}");
    Ok(())
}

#[test]
fn two_tick_front_pulses() {
    let [a, b] = pulses([8, 2, 2, 8, 10, 8, 2, 2]);
    assert_eq!(a, [(0, 2), (2, 1), (4, 1), (8, 2), (8, 0), (10, 1)]);
    assert_eq!(
        b,
        [
            (0, 0),
            (0, 1),
            (8, 2),
            (10, 1),
            (12, 1),
            (16, 2),
            (18, 1),
            (20, 1)
        ]
    );
}
