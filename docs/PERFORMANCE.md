# Using the Intel Mac's eight hardware threads

For a local search with all eight workers and an 8 GiB soft memory budget, run the following from the repository root. The controller samples resident memory at batch boundaries. The budget does not reserve memory or include unrelated programs.

```sh
./redlab campaign start .runs/fast examples/intel-max.json
./redlab campaign progress .runs/fast
```

The preset runs for at most 100,000 distinct queries or 30 minutes, subject to batch boundaries. It uses 512-query batches and commits the results after each batch. To stop after a batch, create an empty `.runs/fast/STOP` file. Remove that file before using `./redlab campaign resume .runs/fast`. See the [campaign guide](CAMPAIGNS.md) for restart and promotion rules.

## Matched throughput experiment

The [six batches](../research/campaign/scaling.jsonl) used an identical 1,536-gene subset of the satwire-63 3×3 edit family. The [test](../scripts/scaling.py) starts fresh persistent Rust workers for each setting, warms them with 32 evaluations, then sends six 256-query batches. All runs produced the same digest and 29 passing screens. These trials include setup failures, with neither SQLite recording nor vanilla verification. Other local work was active. The ranges indicate short test performance and leave sustained thermal behavior open.

| Workers | Queries per second | Peak sampled RSS |
|---:|---:|---:|
| 1 | 322–374 | 26 MiB |
| 4 | 895–1,312 | 45 MiB |
| 8 | 1,423–1,534 | 70 MiB |

Across both repeats the elapsed times totalled 8.8654 seconds with one worker and 2.0807 seconds with eight. The resulting 4.26× throughput gain applies to this workload. To rerun after a release build, use `python3 scripts/scaling.py .runs/scaling.jsonl --size 1536` with a fresh file.

## Concurrent verification

```sh
cargo build --release --locked
python3 scripts/verify_many.py .runs/hatches discoveries/trapdoors/compact --jobs 2
```

Each source directory supplies one build.schem and its interval JSON files. Each matrix runs in a fresh local Java world. A thread pool schedules independent processes, so no mutable world is shared. Every successful matrix generates an evidence ZIP. A failed process leaves its own log and working files and the suite exits unsuccessfully. Use `suite.json` to review all completed statuses. The default two jobs split the logical processors and each Java process has a 2 GiB heap cap. Change the per-process limits using `REDLAB_JAVA_CPUS` and `REDLAB_JAVA_HEAP_MIB`. Processor count is a JVM scheduling hint. Leave room for Rust traces, native Java allocations, the filesystem cache and macOS. These settings apply to the standard validation driver. The separate controls and restart harnesses have their own limits.

Redlab now compares sorted initial states and the full ordered observations directly when both starting grids have unique positions. Equal observations imply equal state and phase projections at every tick. Differences fall through to Tickwright's original comparator for a detailed diagnosis. This avoids rescanning the entire event stream at every tick on matching captures. Both engines are still scored independently.

In the [100,000-query mixed campaign](../research/campaign/intel-max.json), eight workers took 136.92 seconds and used 120 MiB at the largest controller sample. That is approximately 730 queries per second, including early rejects, SQLite checkpoints and score aggregation. The five-target budget was distinct within this run. It overlaps earlier campaigns. No Java promotions were requested by the preset. During simultaneous heavy work macOS reported a CPU speed limit of 38 at one sample. A short isolated result cannot predict long-run throughput.
