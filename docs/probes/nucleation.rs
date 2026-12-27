//! Replay three pre-built fixtures against saved Java 26.3 states.
//! Scope is deliberately limited to lever input and no initial block entities.
use flate2::read::GzDecoder;
use mc_tick::{Bounds, Pos, Simulation, StopReason};
use serde_json::Value;
use std::collections::BTreeMap;
use std::fs::File;
use std::time::Instant;

type State = BTreeMap<[i32; 3], String>;

struct Probe {
    start: State,
    clicks: Vec<(usize, Pos)>,
    expected: Vec<State>,
}

fn xyz(p: &Value) -> [i32; 3] {
    [0, 1, 2].map(|i| p[i].as_i64().unwrap().try_into().unwrap())
}

fn read(name: &str) -> Probe {
    let dir = "../tickwright";
    let game: Value = serde_json::from_reader(GzDecoder::new(
        File::open(format!("{dir}/traces/26.3/{name}@r0.json.gz")).unwrap(),
    ))
    .unwrap();
    let fixture: Value =
        serde_json::from_reader(File::open(format!("{dir}/fixtures/phase1/{name}.json")).unwrap())
            .unwrap();
    assert_eq!(xyz(&game["origin"]), [0, 100, 0]);
    assert_eq!(fixture["ticks"], game["ticks"]);
    let start: State = game["initial"]
        .as_array()
        .unwrap()
        .iter()
        .map(|p| (xyz(p), p[3].as_str().unwrap().to_owned()))
        .collect();
    let clicks = fixture["stimuli"]
        .as_array()
        .unwrap()
        .iter()
        .map(|s| {
            assert_eq!(s["action"], "use");
            let [x, y, z] = xyz(&s["pos"]);
            (s["tick"].as_u64().unwrap() as usize, Pos::new(x, y, z))
        })
        .collect();
    let mut blocks = start.clone();
    let mut expected = Vec::new();
    for tick in 1..=game["ticks"].as_u64().unwrap() {
        for e in game["entries"]
            .as_array()
            .unwrap()
            .iter()
            .filter(|e| e["tick"] == tick && e["kind"] == "set")
        {
            let p = xyz(&e["pos"]);
            if e["state"] == "minecraft:air" {
                blocks.remove(&p);
            } else {
                blocks.insert(p, e["state"].as_str().unwrap().to_owned());
            }
        }
        expected.push(blocks.clone());
    }
    Probe {
        start,
        clicks,
        expected,
    }
}

fn replay(probe: &Probe, check: bool) -> usize {
    let mut sim = Simulation::new(Bounds::new(Pos::new(-3, -3, -3), Pos::new(10, 5, 3)));
    let mut order = vec![];
    for (&[x, y, z], block) in &probe.start {
        let state = sim.registry_mut().intern(block).unwrap();
        let p = Pos::new(x, y, z);
        sim.world_mut().set(p, state).unwrap();
        order.push(p);
    }
    order.sort_by_key(|p| (p.y, p.z, p.x));
    mc_tick::intern_companions(sim.registry_mut());
    let mut table = std::mem::take(sim.behaviours_mut());
    mc_tick::register_all_at(sim.registry_mut(), &mut table, Pos::new(0, 100, 0));
    *sim.behaviours_mut() = table;
    assert!(sim.unknown_report().is_none());
    sim.place_on_place(&order);
    sim.record();
    for (i, expected) in probe.expected.iter().enumerate() {
        for &(at, p) in &probe.clicks {
            if at == i + 1 {
                sim.use_block(p);
            }
        }
        assert_eq!(sim.step(), StopReason::Completed);
        if check {
            let actual: State = sim
                .world()
                .iter_non_air()
                .map(|(p, id)| {
                    (
                        [p.x, p.y, p.z],
                        sim.registry().descriptor(id).unwrap().to_owned(),
                    )
                })
                .collect();
            assert_eq!(&actual, expected, "game tick {}", i + 1);
        }
    }
    sim.recorded().len()
}

fn main() {
    for name in ["lever_lamp", "sticky_piston_pull", "piston_door_2x2"] {
        let probe = read(name);
        let count = replay(&probe, true);
        assert!(count > 0);
        for _ in 0..32 {
            assert_eq!(replay(&probe, false), count);
        }
        let mut rates = Vec::new();
        for _ in 0..5 {
            let start = Instant::now();
            for _ in 0..1024 {
                assert_eq!(replay(&probe, false), count);
            }
            rates.push(1024.0 / start.elapsed().as_secs_f64());
        }
        rates.sort_by(f64::total_cmp);
        println!("{name} {count} writes, runs/s {rates:.1?}");
    }
}
