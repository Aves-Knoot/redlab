# Reproduce secondary dependency checks

Use an empty scratch directory outside this repository. Point `REPO` at the absolute path of this project's root and put a Rust 1.101.0 toolchain and JDK 25 on the path. The commands below use Bash on macOS. They require network access for source, Maven and Cargo dependencies. The check tools do not modify any installed server.

## Graph builder

Build only the upstream standalone Java packages. [Gson 2.10.1](https://repo.maven.apache.org/maven2/com/google/code/gson/gson/2.10.1/) is a test-time dependency of the upstream parser. No jar or upstream Java code is bundled.

```bash
set -eu
git clone https://github.com/itsfrank/MinecraftHDL.git
git -C MinecraftHDL checkout --detach c66690ae2f1ee2b04aae214a694eb6fe0e03d326
curl -fsSL https://repo.maven.apache.org/maven2/com/google/code/gson/gson/2.10.1/gson-2.10.1.jar -o gson.jar
echo '4241c14a7727c34feea6507ec801318a3d4a90f070e4525681079fb94ee4c593  gson.jar' | shasum -a 256 -c -
src=MinecraftHDL/src/main/java
mkdir -p classes
javac -cp gson.jar -d classes "$src"/GraphBuilder/*.java "$src"/GraphBuilder/json_representations/*.java \
    "$src"/MinecraftGraph/*.java "$src"/minecrafthdl/MHDLException.java "$REPO/docs/probes/GraphCheck.java"
/usr/bin/time -l java -Xmx256m -cp gson.jar:classes GraphCheck "MinecraftHDL/src/main/tests/json files/and.json"
```

## Piston and wire replay

Append a test target only to the disposable checkout. The existing suite and the switch probe use the pinned lockfile. Timings from the probe exclude file import and simulator construction. The first batch prints a diagnostic trace of the first two lever changes.

```bash
set -eu
export CARGO_BUILD_JOBS=1 CARGO_PROFILE_TEST_DEBUG=0
git clone https://github.com/azazo1/redstone-rs.git
(
    cd redstone-rs
    git checkout --detach 8984ca59ea2d42e7cd875f2506369ca8e16ecd60
    curl -fsSL https://piston-data.mojang.com/v1/objects/97ccd4c0ed3f81bbb7bfacddd1090b0c56f9bc51/server.jar -o server.jar
    echo 'cd47e7c38328f64768fd17af8fcd8b22496b40b63d4ffee81e71ae059fedcb42  server.jar' | shasum -a 256 -c -
    java -XX:ActiveProcessorCount=1 -Xmx1050m -Djava.awt.headless=true \
        -DbundlerMainClass=net.minecraft.data.Main -jar server.jar --reports --output reports-build
    dest=crates/redstone-java-26/data/26.1.2/reports/minecraft/components
    mkdir -p "$dest"
    cp -R reports-build/reports/minecraft/components/item "$dest/"
    cargo test --locked -p redstone-java-26 --test suite -- --test-threads=1
    cp "$REPO/docs/probes/switch_eval.rs" crates/redstone-java-26/tests/
    printf '\n[[test]]\nname="switch_eval"\npath="tests/switch_eval.rs"\n' >> crates/redstone-java-26/Cargo.toml
    export SWITCH_SCHEM="$REPO/fixtures/nucleation/piston_switch.schem"
    cargo test --locked -p redstone-java-26 --test switch_eval -- --nocapture
)
```

## MCHPRS

The small test manifest points to the unmodified upstream integration tests. This avoids compiling an entire network server. Cargo uses the upstream lockfile as the starting point for this smaller package.

```bash
set -eu
export CARGO_BUILD_JOBS=1 CARGO_PROFILE_TEST_DEBUG=0
git clone https://github.com/MCHPR/MCHPRS.git
git -C MCHPRS checkout --detach 3c93c33066e1e3da568235d9002f2c816384e6e8
(
    cd MCHPRS
    cargo test --locked -p mchprs_redstone -p mchprs_schematic -- --test-threads=1
)
mkdir -p mch-runner
cp "$REPO/docs/probes/mch-runner.toml" mch-runner/Cargo.toml
cp "$REPO/docs/probes/repeat.rs" mch-runner/
cp MCHPRS/Cargo.lock mch-runner/
CARGO_TARGET_DIR="$PWD/MCHPRS/target" cargo test --manifest-path mch-runner/Cargo.toml -- --test-threads=1 --nocapture
```
