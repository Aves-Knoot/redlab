# Reproducible door campaigns

The first three campaigns evaluated **94,800 distinct candidates** after combining overlapping runs. A separate automatic promotion verified the [22-block 2×3 free-air design](../discoveries/paired-2x3/air/README.md) on Java 26.3. Neither imported 3×3 control improved in the restricted edit search.

## Start, inspect, and stop

Run from the repository root. Campaigns operate locally and require no LLM or game account. The launcher builds the release executable and control adapter when starting or resuming. The first three examples use simulation only.

```sh
./redlab campaign start .runs/guided examples/campaign.json --batches 5
./redlab campaign progress .runs/guided
./redlab campaign resume .runs/guided
./redlab campaign best .runs/guided
./redlab campaign start .runs/random examples/random.json
./redlab campaign start .runs/tune examples/tune.json
./redlab campaign combine .runs/union .runs/guided .runs/random .runs/tune
python3 scripts/campaign_table.py .runs/union/union.sqlite .runs/trials.jsonl.gz
```

Create a file called `STOP` in the run directory to request an orderly stop before the next batch. Remove that file before resuming. A completed budget stays complete. The optional `--batches` limit slices a run without changing its total budget. A single writer owns the directory. Each SQLite transaction commits a batch of results, proposal cursor, novelty counts and frontier together. If a worker exits during a batch, the command stops and a resume regenerates that uncommitted batch. Keep interrupted verification directories for diagnosis.

Copy a **stopped** run directory to another machine for merging. The combine command reads consistent database snapshots, checks candidate IDs, requires identical results for duplicate IDs and preserves each input's sequence position and verification status. The union is for analysis. Resume the original campaigns. A shared coordinator and simultaneous writes to the same database are unsupported.

## Configure

| Setting | Meaning |
|---|---|
| weights | Relative target allocation. 2x2, 2x3 and 2x4 generate paired doors. rp56 and rp63 edit distinct [Redstonepedia controls](CONTROLS.md). |
| strategy, seed | Guided prioritizes simple layouts and single edits, then coupled edits. Random uses a seeded modular permutation of indices. Both prioritize the unedited 3×3 reference. |
| evaluations, seconds | Total distinct candidate and elapsed wall-time limits across resumes. Checked between batches and promotions. |
| workers, batch | One persistent Rust process per worker. Batches split by index and reduce in proposal order. Checkpoint after every batch. |
| memory_mib | Soft stop on sampled controller and worker resident memory on POSIX. Sampling misses transient peaks. Java, auxiliary tools and the operating system are outside this count. The JVM heap has its own cap. |
| verify_every, promotions | At each configured evaluation interval and at completion, try up to the remaining promotion allowance per target. Zero interval disables live verification. The unchanged imported baseline is never promoted. |
| reload | Optional boolean. Add two settled server restarts for promoted paired designs. The live example leaves this off. The archived restart was run separately. |

`report.json` is a periodic summary. The progress command reads the latest committed state. Each new batch goes to the active target with the lowest ratio of evaluated count plus one to effective weight. A batch earns up to 50% extra priority from distinct new output signatures and 25% from improving its frontier. Signatures use result class, progress, endpoint times and bounce count. This is a coarse measure of behavior. Pareto comparison minimizes box volume, placed count, opening ticks, closing ticks and temporary loss of a correct state. Equal vectors keep the first representative. A simulated point can be displaced before verification. The status of every attempted promotion remains in the database.

## Verification

```sh
./redlab campaign start .runs/live examples/paired-live.json
./redlab campaign best .runs/live
```

This command uses local Minecraft server resources. Review [third-party terms](../THIRD_PARTY.md) before running it. A promoted paired door must first pass both simulator matrices after construction. Java then checks both intervals, eight transforms and two positions. Archives preserve both sets of traces and checksums. The [live run](../research/campaign/live.json) performed 256 screens and triggered one automatic promotion after 128. Both server matrices passed. The separate restart archive covers one orientation and position.

For imported layouts the fast Rust screen initializes the original coordinate box and applies the edits, settles for one tick, checks two full cycles with 48 ticks between lever clicks, and requires all nine cells, the open frame and exact resting state. A promotion repeats three cycles and rechecks native Java idle timing at the 32 control positions. The fast filter sees end-of-tick occupancy. It can miss transient motion, delayed startup or slower successful designs. Native replay checks observed writes, event order, player collision, reset and piston power. The original orientation, pasted states and pre-extended pistons limit the conclusion. A matrix match does not establish seamlessness, survival placement or a record.

## Results on the 2019 Intel Mac

The [guided](../research/campaign/campaign.json) and [randomized](../research/campaign/random.json) runs each used 16,000 unique queries and two workers with the same single seed. This is a pilot. Counts include early structural rejections. The comparison concerns query efficiency under this grammar. It cannot estimate the probability of a new record.

| Target | Queries per policy | Guided passes | Randomized passes |
|---|---:|---:|---:|
| 2×2 | 1,908 | 78 | 78 |
| 2×3 | 7,040 | 40 | 16 |
| 2×4 | 1,792 | 2 | 0 |
| 3×3 from e78k | 2,636 | 12 | 7 |
| 3×3 from satwire | 2,624 | 37 | 14 |

The two-column generator tries legal serial arm pairs and roof routes, then removes subsets of inert shoulder blocks. It uses temporary floor supports. Many resulting layouts lack supports for the chosen placement sequence. The 2×2 space exhausted under both policies. Guided and randomized runs spent 22.03 and 25.09 seconds respectively. Peak sampled resident totals were 49 and 45 MiB. Concurrent work varied. The first passes include unedited controls.

### Fixed-volume 3×3 timing and material search

The [one-worker sweep](../research/campaign/tune.json) exhausted the declared grammar in 157.94 seconds. It tested one or two distinct occupied cells per edit, outside the aperture and excluding the lever, pistons and heads. Choices include removing a component, changing repeater delay, reorienting observers and repeaters, and swapping among a small palette of conductors, observers, dust, lamp, note block, dropper, obsidian and redstone block. The [generator](../scripts/campaign.py) lists exact states. Most failures occurred during initialization or motion.

| Parent | Unchanged | One edit, pass / tested | Two edits, pass / tested | Best stable opening / closing |
|---|---:|---:|---:|---:|
| e78k | 1 | 10 / 221 | 33 / 23,199 | 36 / 19 |
| satwire | 1 | 23 / 331 | 220 / 52,802 | 15 / 15 |

None of these edits improved the Pareto frontier. No conclusion follows for relocated pistons, an altered lever position, previously empty cells, new wiring topologies, different state initialization or more extensive edits. The [independent repeater validation](THREE.md#independent-java-replay) examined three equivalent completions under actual Java update ordering.

## Recount and provenance

The [union](../research/campaign/union.json) preserves 94,800 unique IDs from 108,555 trial rows. All 13,755 repeated evaluations matched. Each [compressed JSON line](../research/campaign/trials.jsonl.gz) contains a SHA-256 ID, target, gene, screen metrics and a list of source index and one-based sequence number pairs. Source order is guided, randomized, tuning. The SHA-256 digest of the decompressed stream is `f0c5232edf6944452987d58b2856f2b8a38bc8cc73308df301feeb380363498d`. To reproduce ordering use Python 3.14 and grammar 1. Keep the [import attributions](REDSTONEPEDIA.md) with all rp56 and rp63 derivatives.

This is a bounded search implementation. Runtime and memory checks apply between units of work. An active verification can extend beyond the budget. A worker failure can require manual resumption. The fixed grammars, limited benchmark evidence and initial setup of the imported doors still restrict broader record hunting.
