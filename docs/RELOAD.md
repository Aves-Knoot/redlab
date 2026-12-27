# Save and restart checks for Java Edition 26.3

The [single extender](../discoveries/extender/README.md) and [2×2 door](../discoveries/door-2x2/README.md) both operated after two clean JVM restarts. The first restart restored powered mechanisms. The second restored unpowered mechanisms before a change in cadence. Both passed **24 cycles each**, with 2,058 checks per backend and 68,615 ordered events across six captures. The [evidence archive](../evidence/reload.zip) contains the inputs, recorded Minecraft traces, filtered logs, save file digests and results.

| Build | Origin, orientation | Game ticks between clicks | Restored non-air positions, powered then unpowered | Checks per backend | Ordered events |
|---|---|---|---|---:|---:|
| Single extender | (0, 100, 0), r0 | 8 then 12 | 7 then 6 | 296 | 5,103 |
| 2×2 door | (15, 100, −1), r0 | 10 then 14 | 28 then 24 | 1,762 | 63,512 |

The door spans the x=16 chunk boundary. The restored counts include piston heads and reflect the device's current state. Use the construction schematic when counting materials.

## Repeat locally

Run these Bash commands at the repository root. The live test uses Java 25, Python 3.12+, Rust and the pinned server described in [third-party terms](../THIRD_PARTY.md). Skip the local toolchain setup if these are already on your PATH.

```bash
if [[ -f ../work/env.sh ]]; then
  source ../work/env.sh
  export JAVA_HOME="$PWD/../work/java/Contents/Home"
  export PATH="$JAVA_HOME/bin:$PATH"
  export REDLAB_CACHE="$PWD/../work/minecraft-cache"
fi
./redlab --help
python3 scripts/reload.py .runs/restart
```

Use a fresh destination for each run. After a release build, the following command checks the archived observations against fresh Rust simulations without launching a JVM or downloading game files.

```bash
python3 scripts/reload.py .runs/restart-audit --replay evidence/reload.zip
```

A live run writes `summary.json`, per-stage input fixtures, game traces, logs, save digests and, on success, `reload.zip`. Each JVM sees two processors and a 1,400 MiB heap cap. Each has a 600-second timeout. The script uses a private temporary world and removes it on exit. The archive excludes the world, game binaries and local installation paths.

## What the test establishes

1. The [reload script](../scripts/reload.py) uses [the standard preparation code](../scripts/vanilla.py) for the server and Java agent. It checks the SHA-256 of [Tickwright's MIT-licensed capture driver](https://github.com/httptim/tickwright/blob/5ad71da4b5449da3605185c91049beb7459fe28a/harness/src/tickwright/harness/Capture.java) before compiling a temporary copy. That copy omits the normal deletion of the universe and clearing of the test boxes. It also flushes saves and closes the server before exit. The observer hooks and gameplay code are unchanged. Entity tracking, experimental rules and update-limit overrides are absent.
2. The first JVM starts a fresh GameTest world with two disjoint observation boxes. The test supplies the stone foundations, then uses player placement actions for all three extender components and all twenty door components. It compares every in-box position with the schematic after placement. Three lever clicks leave the devices powered. The test flushes the world to disk and closes the JVM.
3. A second JVM opens the same storage, waits for ticking chunks and the driver's normal settling period, and reads the initial state. The restarted fixtures have empty block lists and contain only lever uses. Twenty-one more clicks complete twelve cycles at the starting cadence, leaving both builds unpowered. After a second save and shutdown, a third JVM opens the same storage and runs another twelve cycles with four extra game ticks between clicks.
4. The audit requires evidence of persistent chunk loading and compares each post-restart snapshot with the previous Minecraft endpoint and the expected simulation state. It scores each backend independently and compares the ordered event lists after shifting only the time origin. During the original cadence, one uninterrupted simulation spans the split. For the slower cadence, the reference starts from a fresh simulation of the same construction and excludes placement from the comparison. The live world is never rebuilt after the first process.

The test covers two settled states, one orientation and one origin per mechanism. It checks persisted chunks in GameTest, whose server starts with test-level settings. It does not establish continuity of all global world metadata, mid-motion recovery, crash recovery, player reachability or arbitrary environmental conditions. Startup, settling and shutdown are outside the recorded tick windows. A future test should save during piston motion and compare pending updates and block entities after the restart.
