#!/usr/bin/env bash
# Local checks. Pass --live to include a new official Minecraft server capture.
set -euo pipefail
cd "$(dirname "$0")/.."
cargo fmt --check
cargo test --release --locked -j 2
cargo clippy --release --locked --all-targets -- -D warnings
cargo build --release --locked --bins --examples -j 1
python3 -B -m unittest discover -s research/planar
python3 -B -m unittest discover -s research/planar2
python3 -B -m unittest discover -s research/planar3
python3 -B -m unittest discover -s research/alternative
python3 -B -m unittest discover -s research/passive
python3 -B -m unittest discover -s research/through
python3 -B -m unittest discover -s research/upper
python3 -B -m unittest discover -s research/reach
python3 -B scripts/three_hall_test.py
python3 -B research/cart/test_cart.py
python3 -B research/cart_return/test_return.py
python3 -B research/plate/test_plate.py
python3 -B -m unittest discover -s research/drives
cargo test --release --locked --example pulse_timing
python3 -B -m unittest discover -s research/pulses
REDLAB_BIN="${CARGO_TARGET_DIR:-$PWD/target}/release/redlab" python3 -B -m unittest discover -s records
REDLAB_BIN="${CARGO_TARGET_DIR:-$PWD/target}/release/redlab" python3 -B -m unittest discover -s scripts
python3 -B -m unittest discover -s research/three -p test_recover.py
python3 -B -m unittest discover -s research/three/assembly
python3 -B -m unittest discover -s research/column
python3 -B -m unittest discover -s scripts -p spatial_tests.py
python3 records/catalog.py check
mkdir -p .runs
run=$(mktemp -d .runs/check.XXXXXXXX)
./redlab search examples/extender.json "$run/full"
python3 - "$run" <<'PY'
import json, pathlib, sys
p = json.loads(pathlib.Path("examples/extender.json").read_text())
p.update(workers=1, batch=50, budget=1500)
(pathlib.Path(sys.argv[1]) / "short.json").write_text(json.dumps(p))
PY
./redlab search "$run/short.json" "$run/resumed"
./redlab resume "$run/resumed"
cmp "$run/full/best.schem" "$run/resumed/best.schem"
python3 - "$run" <<'PY'
import json, pathlib, sys
run = pathlib.Path(sys.argv[1])
a, b = [json.loads((run / name / "checkpoint.json").read_bytes()) for name in ("full", "resumed")]
assert a["hits"] == b["hits"] and a["evaluated"] == b["evaluated"] == 2952
PY
./redlab door-study "$run/doors"
./redlab synthesize examples/paired-2x3.json "$run/paired"
for f in build.schem interval-8.json interval-12.json provenance.json; do
    cmp "$run/paired/best/$f" "discoveries/paired-2x3/$f"
done
./redlab extender-study "$run/down"
for f in build.schem interval-20.json interval-28.json matrix.json; do
    cmp "$run/down/best/$f" "discoveries/down-double/best/$f"
done
python3 -B scripts/down_evidence.py
if [[ ${1:-} == --live ]]; then
    ./redlab verify fixtures/nucleation/piston_switch.schem fixtures/switch.json "$run/import"
    ./redlab verify fixtures/switch_cross.json fixtures/switch_build.json "$run/placement" --matrix
    ./redlab verify "$run/full/best.schem" "$run/full/best.json" "$run/generated" --matrix
    for v in baseline optimized; do
        ./redlab verify "$run/doors/$v/build.schem" "$run/doors/$v/protocol.json" "$run/$v" --matrix
    done
fi
echo "Review $run"
