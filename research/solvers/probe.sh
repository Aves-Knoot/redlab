#!/bin/sh
# Intel macOS or Linux x86-64. Python only supplies a pinned native library.
set -eu
cd "$(dirname "$0")"
venv=${SOLVER_VENV:-.venv}
if [ ! -x "$venv/bin/python" ]; then
    python3 -m venv "$venv"
fi
"$venv/bin/python" -m pip install --disable-pip-version-check --only-binary :all: --require-hashes -r requirements.txt
Z3_LIBRARY_PATH_OVERRIDE=$("$venv/bin/python" -c 'from pathlib import Path
import z3
if z3.get_version()[:3] != (5,5,0): raise SystemExit("expected Z3 5.5.0")
print(Path(z3.__file__).resolve().parent / "lib")')
export Z3_LIBRARY_PATH_OVERRIDE Z3_SYS_Z3_VERSION=5.5.0 Z3_NO_PKG_CONFIG=1
# Cargo uses ASCII unit separators between encoded rustc arguments.
CARGO_ENCODED_RUSTFLAGS=$(printf '%s\037%s' -C "link-arg=-Wl,-rpath,$Z3_LIBRARY_PATH_OVERRIDE")
export CARGO_ENCODED_RUSTFLAGS
cargo test --locked --release -j 1
cargo run --locked --release -j 1 -- "${1:-10}"
