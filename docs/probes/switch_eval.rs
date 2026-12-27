use redstone_core::{Action, BlockPos, BlockStateId, Simulation, SimulationConfig};
use redstone_io::{StructureLoader, StructureStateResolver};
use redstone_java_26::{Java26Registry, Java26Rules, StateResolveError, StateResolver};
use std::collections::BTreeMap;

struct Resolver(Java26Registry);
impl StructureStateResolver for Resolver {
    type Error = StateResolveError;
    fn air_state(&self) -> BlockStateId {
        self.0.air_state()
    }
    fn resolve_state(
        &mut self,
        key: &str,
        props: &BTreeMap<String, String>,
    ) -> Result<BlockStateId, Self::Error> {
        self.0.resolve_state(key, props)
    }
}

#[test]
fn piston_switch() {
    let schematic = std::env::var("SWITCH_SCHEM").unwrap();
    let mut resolver = Resolver(Java26Registry::new());
    let load = StructureLoader::load(&schematic, BlockPos::new(2, 0, 0), &mut resolver).unwrap();
    let mut sim = Simulation::load(
        Java26Rules::new(resolver.0),
        load.world,
        SimulationConfig {
            strict: true,
            ..Default::default()
        },
    )
    .unwrap();
    for run in 0..4 {
        let start = std::time::Instant::now();
        for i in 0..200 {
            for tick in 1..=10 {
                if tick == 1 {
                    sim.step_with_actions(&[Action::PullLever {
                        pos: BlockPos::new(2, 1, 1),
                    }])
                    .unwrap();
                } else {
                    sim.step().unwrap();
                }
                let power = |p| {
                    sim.rules()
                        .registry()
                        .state(sim.world().get_block(p))
                        .unwrap()
                        .int_property("power")
                        .unwrap()
                };
                let readings = (power(BlockPos::new(4, 1, 0)), power(BlockPos::new(5, 1, 2)));
                if i < 2 && run == 0 {
                    eprintln!("toggle {i} tick {tick}: {readings:?}");
                }
                if tick == 10 {
                    assert_eq!(readings, if i % 2 == 0 { (0, 15) } else { (15, 0) });
                }
            }
        }
        eprintln!("2000 game ticks: {:?}", start.elapsed());
    }
}
