//! Time full construction + exercise of upstream T flip-flop test cases.
include!("../MCHPRS/tests/timings.rs");

#[test]
fn measure_replays() {
    use mchprs_redpiler::BackendVariant::Direct;
    let variants = [
        ("event", TestBackend::Redstone),
        (
            "compiled",
            TestBackend::Redpiler {
                variant: Direct,
                optimize: false,
            },
        ),
        (
            "optimized",
            TestBackend::Redpiler {
                variant: Direct,
                optimize: true,
            },
        ),
    ];
    for (name, backend) in variants {
        for _ in 0..10 {
            repeater_t_flip_flop(backend);
        }
        for _ in 0..3 {
            let start = std::time::Instant::now();
            for _ in 0..100 {
                repeater_t_flip_flop(backend);
            }
            eprintln!("{name} 100 T flip-flop replays: {:?}", start.elapsed());
        }
    }
}
