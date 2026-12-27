"""Local, resumable campaign controller. Rust performs every tick."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import sqlite3
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
BIN = Path(os.environ.get("REDLAB_BIN", ROOT / "target/release/redlab")).resolve()
TARGETS = ("2x2", "2x3", "2x4", "rp56", "rp63")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def pack(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(o):
    return hashlib.sha256(pack(o).encode()).hexdigest()


def save(path, obj):
    tmp = path.with_suffix(".part")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)


def read(path):
    return json.loads(path.read_bytes())


def controls(label):
    """Only real cell changes, keeping the aperture, lever and piston train."""
    layout = read(ROOT / "records/redstonepedia" / label[2:] / "layout.json")
    cells = {
        (x, y): layout["palette"][c]
        for y, (line,) in enumerate(layout["layers"])
        for x, c in enumerate(line)
        if c != "."
    }
    delay, remove, rotate, replace = [], [], [], []
    for (x, y), old in sorted(cells.items()):
        if (2 <= x <= 4 and 3 <= y <= 5) or "lever" in old or "piston" in old:
            continue
        remove.append((x, y, "minecraft:air"))
        if "repeater" in old:
            for i in range(1, 5):
                new = re.sub("delay=.", f"delay={i}", old)
                if new != old:
                    delay.append((x, y, new))
        if "observer" in old or "repeater" in old:
            for d in ["east", "west"] + (["up", "down"] if "observer" in old else []):
                new = re.sub("facing=[a-z]+", "facing=" + d, old)
                if new != old:
                    rotate.append((x, y, new))
        for name in (
            "stone",
            "redstone_lamp[lit=false]",
            "note_block[instrument=harp,note=0,powered=false]",
            "dropper[facing=north,triggered=false]",
            "obsidian",
            "redstone_block",
            "redstone_wire[east=side,north=none,power=0,south=none,west=side]",
            *[f"observer[facing={d},powered=false]" for d in ("east", "west", "up", "down")],
        ):
            new = "minecraft:" + name
            if new != old and (x, y, new) not in rotate:
                replace.append((x, y, new))
    return delay, remove, rotate, replace


def permutation(n, rng):
    step = rng.randrange(1, n)
    while math.gcd(step, n) != 1:
        step = (step + 1) % n
    start = rng.randrange(n)
    return lambda i: (start + step * i) % n


class Space:
    def __init__(self, target, spec, seed, strategy):
        self.target = target
        rng = random.Random(f"{seed}/{target}")
        self.paired = target.startswith("2")
        if self.paired:
            height = int(target[-1])
            self.variants = []
            for i, (a, b) in enumerate(spec["pairs"][height - 2]):
                moving = a | (b << height)
                self.variants.extend((i, m) for m in range(1 << (2 * height)) if not m & moving)
            self.variants.sort(key=lambda v: (v[1].bit_count(), v[0], v[1]))
            self.n = len(self.variants) * spec["routes"]
        else:
            import itertools

            delay, remove, rotate, replace = controls(target)
            rng.shuffle(replace)
            self.edits = delay + remove + rotate + replace
            self.priority = list(itertools.combinations(delay, 2))
            self.n = 1 + len(self.edits) + len(self.priority) + len(self.edits) ** 2
            self.coupled = permutation(len(self.edits) ** 2, rng)
        self.order = permutation(self.n, rng) if strategy == "random" else lambda i: i

    def gene(self, i):
        # Keep the reference at index zero for both policies.
        if self.paired:
            route, variant = divmod(self.order(i), len(self.variants))
            layout, mask = self.variants[variant]
            return dict(route=route, layout=layout, mask=mask)
        if i == 0:
            return {"edits": []}
        index = self.order(i)
        if index == 0:
            index = self.order(0)
        index -= 1
        n = len(self.edits)
        if index < n:
            return {"edits": [self.edits[index]]}
        index -= n
        if index < len(self.priority):
            a, b = self.priority[index]
        else:
            x, y = divmod(self.coupled(index - len(self.priority)), n)
            if x >= y:
                return None
            a, b = self.edits[x], self.edits[y]
        if a[:2] == b[:2]:
            return None
        return {"edits": sorted([a, b])}


class Worker:
    def __init__(self):
        self.process = subprocess.Popen(
            [BIN, "batch-worker"],
            cwd=ROOT,
            text=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            bufsize=1,
        )
        self.spec = json.loads(self.process.stdout.readline())

    def evaluate(self, task):
        target, genes, export = task
        self.process.stdin.write(pack(dict(target=target, genes=genes, export=export)) + "\n")
        self.process.stdin.flush()
        rows = json.loads(self.process.stdout.readline())
        require(len(rows) == len(genes), "Incomplete batch")
        return rows

    def close(self):
        self.process.stdin.close()
        try:
            self.process.wait(5)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            self.process.wait()
        self.process.stdout.close()


def evaluate(pool, workers, target, genes):
    tasks = [(target, genes[k :: len(workers)], False) for k in range(len(workers))]
    rows = [None] * len(genes)
    for k, chunk in enumerate(pool.map(lambda w, t: w.evaluate(t), workers, tasks)):
        rows[k :: len(workers)] = chunk
    return rows


def cost(row):
    return [row["volume"], row["placed"], row["open"], row["close"], row["bounce"]]


def dominates(a, b):
    return all(x <= y for x, y in zip(a, b, strict=True))


def retain(front, key, row):
    score = cost(row)
    if any(dominates(v, score) for v in front.values()):
        return False
    for k in list(front):
        if dominates(score, front[k]):
            del front[k]
    front[key] = score
    return True


def validate(c):
    require(
        not (
            set(c)
            - {
                "seed",
                "workers",
                "batch",
                "evaluations",
                "seconds",
                "memory_mib",
                "verify_every",
                "promotions",
                "strategy",
                "weights",
                "reload",
            }
        ),
        "Unexpected configuration field",
    )
    require(type(c.get("reload", False)) is bool, "Invalid reload option")
    require(not c.get("reload") or c["verify_every"], "Reload requires verification")
    for key, lo, hi in [
        ("seed", 0, 2**63 - 1),
        ("workers", 1, 8),
        ("batch", 1, 1024),
        ("evaluations", 1, 10**9),
        ("seconds", 1, 86400 * 30),
        ("memory_mib", 64, 65536),
        ("verify_every", 0, 10**9),
        ("promotions", 1, 50),
    ]:
        require(type(c[key]) is int and lo <= c[key] <= hi, f"Invalid {key}")
    require(c["strategy"] in ("random", "guided"), "Unknown strategy")
    require(
        c["weights"]
        and all(k in TARGETS and type(w) is int and 0 < w <= 1000 for k, w in c["weights"].items()),
        "Invalid target weights",
    )
    require(c["memory_mib"] >= 64 + 48 * c["workers"], "Too little memory for requested workers")
    require(
        not c["verify_every"] or c["memory_mib"] >= 2304, "Reserve at least 2304 MiB for GameTest"
    )


def usage(workers):
    if os.name != "posix":
        return None, None
    pids = [str(os.getpid())] + [str(w.process.pid) for w in workers]
    data = subprocess.check_output(["ps", "-o", "rss=,time=", "-p", ",".join(pids)], text=True)
    rss = 0
    cpu = 0
    for line in data.splitlines():
        size, clock = line.split()
        rss += int(size)
        days, _, stamp = clock.rpartition("-")
        cpu += int(days or "0") * 86400
        cpu += sum(float(x) * 60**i for i, x in enumerate(reversed(stamp.split(":"))))
    return rss // 1024, cpu


def new_state(config):
    targets = {
        t: dict(
            cursor=0,
            unique=0,
            duplicates=0,
            skipped=0,
            front={},
            statuses={},
            new=0,
            novelty=0,
            attempts=0,
            seconds=0.0,
            bonus=1.0,
        )
        for t in config["weights"]
    }
    return dict(
        version=1, unique=0, targets=targets, seconds=0.0, peak_mib=0, batches=0, verified_at=0
    )


def schema(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS state(slot INTEGER PRIMARY KEY, body TEXT);
    CREATE TABLE IF NOT EXISTS candidates(id TEXT PRIMARY KEY, target TEXT, gene TEXT,
         metrics TEXT, discovered INTEGER, seq INTEGER UNIQUE);
    CREATE TABLE IF NOT EXISTS signatures(target TEXT, signature TEXT, PRIMARY KEY(target,signature));
    CREATE TABLE IF NOT EXISTS promotions(id TEXT PRIMARY KEY, outcome TEXT);
    """)


def checkpoint(db, state):
    db.execute("INSERT OR REPLACE INTO state VALUES(0,?)", (pack(state),))


def choose(state, spaces, cfg):
    active = [t for t, s in state["targets"].items() if s["cursor"] < spaces[t].n]

    def rank(t):
        s = state["targets"][t]
        return ((s["unique"] + 1) / (cfg["weights"][t] * s["bonus"]), t)

    return min(active, key=rank, default=None)


def advance(db, state, target, count, space, pool, workers):
    s = state["targets"][target]
    genes = {}
    start = time.monotonic()
    while len(genes) < count and s["cursor"] < space.n:
        g = space.gene(s["cursor"])
        s["cursor"] += 1
        if g is None:
            s["skipped"] += 1
            continue
        key = digest([1, target, g])
        if key in genes or db.execute("SELECT 1 FROM candidates WHERE id=?", (key,)).fetchone():
            s["duplicates"] += 1
            continue
        genes[key] = g
    rows = evaluate(pool, workers, target, list(genes.values()))
    improvements = novelty = 0
    for (key, g), r in zip(genes.items(), rows, strict=True):
        state["unique"] += 1
        s["unique"] += 1
        status = r["status"]
        s["statuses"][status] = s["statuses"].get(status, 0) + 1
        db.execute(
            "INSERT INTO candidates VALUES(?,?,?,?,?,?)",
            (key, target, pack(g), pack(r), int(time.time()), state["unique"]),
        )
        signature = pack([status, r["progress"], r["open"], r["close"], r["bounce"]])
        novelty += db.execute(
            "INSERT OR IGNORE INTO signatures VALUES(?,?)", (target, signature)
        ).rowcount
        if status == "screened":
            improvements += retain(s["front"], key, r)
    s["new"] += improvements
    s["novelty"] += novelty
    s["bonus"] = 1 + min(0.5, novelty / max(1, len(rows))) + 0.25 * bool(improvements)
    s["seconds"] += time.monotonic() - start
    state["batches"] += 1
    state["last_target"] = target


def refs_verify(run, label, artifact, row, engine=None, replay=None):
    import controls as oracle

    base = ROOT / "records/redstonepedia"
    ports = read(base / label[2:] / "ports.json")
    offsets = read(base / "offsets.json")
    require(
        len(set(map(tuple, offsets))) == 32 and ports["lever"] == artifact["lever"],
        "Incorrect geometry",
    )
    layout = artifact["layout"]
    blocks = sorted(
        [x, y, z, "minecraft:" + layout["palette"][c].removeprefix("minecraft:")]
        for y, layer in enumerate(layout["layers"])
        for z, line in enumerate(layer)
        for x, c in enumerate(line)
        if c != "."
    )
    require(len(blocks) == row["occupied"], "Occupancy mismatch")
    fixtures = run / "fixtures"
    fixtures.mkdir()
    keys = []
    for i, offset in enumerate(offsets):
        origin = [a + b for a, b in zip(offset, ports["source_origin"], strict=True)]
        name = f"edit{label}_{i:02}"
        key = name + "@r0"
        f = dict(
            format=1,
            id=key,
            name=name,
            transform="r0",
            levels=oracle.STAGES,
            size=ports["size"],
            origin=origin,
            margin=5,
            ticks=2400,
            blocks=blocks,
            stimuli=[],
            lever=ports["lever"],
        )
        save(fixtures / (key + ".json"), f)
        keys.append(key)
    previous = None
    if replay:
        cases = {k: (label, read(fixtures / (k + ".json")), ports, None) for k in keys}
        previous = oracle.restore(replay, run, cases)
    else:
        require(oracle.capture(run) == 0, "GameTest did not complete")
    oracle.timed(run, run / "timed")
    engine = engine or BIN.parent / "examples/control_trace"
    subprocess.run([engine, run / "timed", run / "engine"], check=True, cwd=ROOT)
    results = {}
    for key in keys:
        name = key + ".json"
        f = read(run / "timed" / name)
        real = read(run / "vanilla" / name)
        sim = read(run / "engine" / name)
        dims = [7, 8 if label == "rp56" else 9, 1]
        expect = dict(dimensions=dims, volume=int(label[2:]), placed=row["placed"])
        r = oracle.compare(f, ports, real, sim, expect)
        m = r["java"]
        t = [max(e["stable_gt"] or 999 for e in m["edges"][j::2]) for j in (0, 1)]
        r["timings"] = t
        r["bounds"] = all(
            all(0 <= x < n for x, n in zip(e["pos"], f["size"], strict=True))
            for e in real["entries"]
            if e["kind"] == "set" and e["state"] != "minecraft:air"
        )
        r["ok"] = bool(
            r["match"]
            and all(r["source_checks"].values())
            and r["bounds"]
            and m["axial_frame_checks"]
            and m["native_air_equivalent"]
            and m["with_lever"] == f["size"]
            and t == [row["open"], row["close"]]
        )
        for sub in ("vanilla", "engine", "fixtures"):
            r[sub.removesuffix("s") + "_sha256"] = oracle.digest(run / sub / name)
        r["power_sha256"] = hashlib.sha256(oracle.compact(real["probe"]["powers"])).hexdigest()
        results[key] = r
    report = dict(
        results=results,
        game="26.3",
        server_sha256=oracle.vanilla.DIGEST,
        scope="import derivative, raw setup, one orientation",
        passed=all(r["ok"] for r in results.values()),
    )
    save(run / "results.json", report)
    if previous:
        require(previous == report, "Replayed results differ")
    else:
        oracle.pack(run, run / "evidence.zip", report)
    return dict(
        status="java_raw_match" if report["passed"] else "rejected",
        cases=len(results),
        passed=sum(r["ok"] for r in results.values()),
        events=sum(r["event_count"] for r in results.values()),
    )


def reload_candidate(d):
    subprocess.run(
        [
            sys.executable,
            ROOT / "scripts/reload.py",
            d / "restart",
            "--binary",
            BIN,
            "--candidate",
            d,
        ],
        cwd=ROOT,
        check=True,
    )
    summary = read(d / "restart/summary.json")
    cases = [r for r in summary["captures"] if r["case"] == "candidate"]
    require(
        summary["passed"] and len(cases) == 3 and all(r["passed"] for r in cases),
        "Incomplete restart",
    )
    return dict(
        reload_events=sum(r["event_count"] for r in cases),
        reload_checks=sum(r["vanilla"]["total"] for r in cases),
        reload="settled_match",
    )


def promote(db, state, run, worker, cfg):
    from archive import archive

    for target, stats in state["targets"].items():
        for key in stats["front"]:
            if db.execute("SELECT 1 FROM promotions WHERE id=?", (key,)).fetchone():
                continue
            if stats["attempts"] >= cfg["promotions"]:
                break
            gene, metrics, stamp = db.execute(
                "SELECT gene,metrics,discovered FROM candidates WHERE id=?", (key,)
            ).fetchone()
            gene = json.loads(gene)
            require(key == digest([1, target, gene]), "Corrupt candidate ID")
            if target.startswith("rp") and not gene["edits"]:
                continue
            d = run / "promotions" / key
            if d.exists():
                d.rename(d.with_name(key + f".interrupted-{time.time_ns()}"))
            d.mkdir(parents=True)
            report = worker.evaluate((target, [gene], True))[0]
            outcome = dict(status="rejected_matrix")
            if report["status"] == "screened":
                a = report.pop("artifact")
                save(d / "layout.json", a["layout"])
                save(
                    d / "provenance.json",
                    dict(
                        id=key,
                        target=target,
                        gene=gene,
                        seed=cfg["seed"],
                        time=stamp,
                        screen=json.loads(metrics),
                        matrix=report,
                        grammar=1,
                        minecraft="26.3",
                        parent="Redstonepedia " + target[2:]
                        if target.startswith("rp")
                        else "paired grammar",
                        extras={k: v for k, v in a.items() if k != "layout"},
                    ),
                )
                for ext in ("schem", "nbt", "litematic"):
                    subprocess.run(
                        [BIN, "export", d / "layout.json", d / f"build.{ext}"], check=True, cwd=ROOT
                    )
                if target.startswith("rp"):
                    outcome = refs_verify(d, target, a, report)
                else:
                    outcome = dict(status="java_matrix_match", cases=0, passed=0, events=0)
                    for protocol in a["protocols"]:
                        interval = protocol["interval"]
                        p = d / f"interval-{interval}.json"
                        save(p, protocol)
                        dest = d / f"live-{interval}"
                        with (d / f"verify-{interval}.log").open("w") as log:
                            child = subprocess.run(
                                [BIN, "verify", d / "build.schem", p, dest, "--matrix"],
                                cwd=ROOT,
                                stdout=log,
                                stderr=subprocess.STDOUT,
                                timeout=1200,
                            )
                        rows = read(dest / "results.json")
                        require(
                            len(rows) == 16 and all("vanilla" in r for r in rows),
                            "Incomplete verification",
                        )
                        outcome["cases"] += len(rows)
                        outcome["passed"] += sum(r["status"] == "valid_for_test" for r in rows)
                        outcome["events"] += sum(
                            len(read(f)["entries"]) for f in (dest / "vanilla").glob("*.json")
                        )
                        if child.returncode or outcome["passed"] != outcome["cases"]:
                            outcome["status"] = "rejected"
                        else:
                            archive(dest, d / f"interval-{interval}.zip")
                    if outcome["status"] == "java_matrix_match" and cfg.get("reload", False):
                        outcome.update(reload_candidate(d))
            db.execute("INSERT INTO promotions VALUES(?,?)", (key, pack(outcome)))
            stats["attempts"] += 1
            save(d / "verification.json", outcome)
            checkpoint(db, state)
            db.commit()
    state["verified_at"] = state["unique"]


def report(db, state, run):
    summary = json.loads(pack(state))
    for t, s in summary["targets"].items():
        s["per_second"] = round(s["unique"] / max(s["seconds"], 1e-6), 2)
        s["origin"] = "import derivative" if t.startswith("rp") else "generated"
        s["record_status"] = "unconfirmed"
    summary["promotions"] = {
        k: json.loads(v) for k, v in db.execute("SELECT id,outcome FROM promotions")
    }
    save(run / "report.json", summary)
    return summary


def run_campaign(cfg, run, limit=None):
    validate(cfg)
    run.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        lock = stack.enter_context((run / "owner.lock").open("a+"))
        if os.name == "posix":
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        else:
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        db = sqlite3.connect(run / "campaign.sqlite")
        stack.callback(db.close)
        schema(db)
        workers = []
        for _ in range(cfg["workers"]):
            worker = Worker()
            stack.callback(worker.close)
            workers.append(worker)
        pool = stack.enter_context(ThreadPoolExecutor(max_workers=len(workers)))
        spec = workers[0].spec
        spaces = {t: Space(t, spec, cfg["seed"], cfg["strategy"]) for t in cfg["weights"]}
        identity = digest(
            [cfg, spec, sys.version_info[:2], {t: vars(s).get("edits") for t, s in spaces.items()}]
        )
        old = db.execute("SELECT body FROM state WHERE slot=0").fetchone()
        if old:
            state = json.loads(old[0])
            require(state["identity"] == identity, "Incompatible configuration or grammar")
        else:
            state = new_state(cfg)
            state.update(identity=identity, config=cfg, started=int(time.time()), cpu_seconds=0)
            save(run / "config.json", cfg)
            checkpoint(db, state)
            db.commit()

        start = time.monotonic()
        previous = state["seconds"]
        sessions = 0
        _, initial_cpu = usage(workers)
        prev_cpu = state.get("cpu_seconds") or 0
        state.pop("reason", None)

        def tick():
            state["seconds"] = previous + time.monotonic() - start

        while True:
            tick()
            if (run / "STOP").exists():
                reason = "stopped"
                break
            if state["seconds"] >= cfg["seconds"]:
                reason = "time"
                break
            current, cpu = usage(workers)
            state["cpu_seconds"] = None if cpu is None else round(prev_cpu + cpu - initial_cpu, 3)
            state["peak_mib"] = max(current or 0, state["peak_mib"])
            if current and current > cfg["memory_mib"]:
                reason = "memory"
                break
            remaining = cfg["evaluations"] - state["unique"]
            target = choose(state, spaces, cfg)
            final = not remaining or not target
            due = (
                state["unique"] > state["verified_at"]
                and state["unique"] - state["verified_at"] >= cfg["verify_every"]
            )
            if cfg["verify_every"] and (due or final):
                promote(db, state, run, workers[0], cfg)
                tick()
                checkpoint(db, state)
                db.commit()
                if not final:
                    continue
            if final:
                reason = "budget" if not remaining else "exhausted"
                break
            if limit and sessions >= limit:
                reason = "slice"
                break
            advance(db, state, target, min(remaining, cfg["batch"]), spaces[target], pool, workers)
            sessions += 1
            tick()
            checkpoint(db, state)
            db.commit()
            if sessions == 1 or sessions % 10 == 0:
                report(db, state, run)
                print(
                    f"{target} | {state['unique']} unique | {state['seconds']:.2f}s | {current} MiB",
                    flush=True,
                )
        tick()
        state["reason"] = reason
        checkpoint(db, state)
        db.commit()
        report(db, state, run)
        print(f"{reason} after {state['unique']} unique trials")
        return state


def combine(destination, inputs):
    """Union completed trial rows into a new, non-resumable result database."""
    require(not destination.exists() and inputs, "Choose new output path and input runs")
    destination.mkdir(parents=True)
    stats = {"unique": 0, "duplicates": 0, "frontiers": {}, "sources": []}
    with closing(sqlite3.connect(destination / "union.sqlite")) as db:
        db.execute("CREATE TABLE results(id TEXT PRIMARY KEY,target TEXT,gene TEXT,metrics TEXT)")
        db.execute("CREATE TABLE provenance(id TEXT,source INTEGER,seq INTEGER,verification TEXT)")
        for n, path in enumerate(inputs):
            uri = (path / "campaign.sqlite").as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True)) as source:
                source.execute("BEGIN")
                metadata = json.loads(
                    source.execute("SELECT body FROM state WHERE slot=0").fetchone()[0]
                )
                require(metadata["version"] == 1, "Incompatible database")
                stats["sources"].append(
                    {
                        "identity": metadata["identity"],
                        "config": metadata["config"],
                        "unique": metadata["unique"],
                    }
                )
                count = 0
                for key, t, g, r, seq, outcome in source.execute(
                    """SELECT id,target,gene,metrics,seq,outcome FROM candidates
                    LEFT JOIN promotions USING(id) ORDER BY seq"""
                ):
                    require(key == digest([1, t, json.loads(g)]), "Corrupt candidate ID")
                    count += 1
                    db.execute("INSERT INTO provenance VALUES(?,?,?,?)", (key, n, seq, outcome))
                    if not db.execute(
                        "INSERT OR IGNORE INTO results VALUES(?,?,?,?)", (key, t, g, r)
                    ).rowcount:
                        old = db.execute(
                            "SELECT metrics FROM results WHERE id=?", (key,)
                        ).fetchone()[0]
                        require(old == r, f"Inconsistent simulations for {key}")
                        stats["duplicates"] += 1
                        continue
                    stats["unique"] += 1
                    row = json.loads(r)
                    if row["status"] == "screened":
                        retain(stats["frontiers"].setdefault(t, {}), key, row)
                require(count == metadata["unique"], "Source count mismatch")
        db.commit()
    save(destination / "summary.json", stats)
    return stats


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    for action in ("start", "resume", "progress", "best"):
        cmd = sub.add_parser(action)
        cmd.add_argument("run", type=Path)
        if action == "start":
            cmd.add_argument("config", type=Path)
        if action in ("start", "resume"):
            cmd.add_argument("--batches", type=int)
    merge = sub.add_parser("combine")
    merge.add_argument("run", type=Path)
    merge.add_argument("sources", type=Path, nargs="+")
    a = p.parse_args()
    run = a.run.resolve()
    if a.action == "combine":
        print(pack(combine(run, [path.resolve() for path in a.sources])))
        return
    if a.action in ("start", "resume"):
        if a.action == "start":
            require(not run.exists(), "Choose an unused directory")
        cfg = read(a.config if a.action == "start" else run / "config.json")
        run_campaign(cfg, run, a.batches)
    else:
        with closing(
            sqlite3.connect((run / "campaign.sqlite").as_uri() + "?mode=ro", uri=True)
        ) as db:
            state = json.loads(db.execute("SELECT body FROM state WHERE slot=0").fetchone()[0])
            if a.action == "progress":
                print(json.dumps(state, indent=2))
            else:
                for target, t in state["targets"].items():
                    for key in t["front"]:
                        g, r, v = db.execute(
                            """SELECT gene,metrics,outcome FROM candidates
                         LEFT JOIN promotions USING(id) WHERE id=?""",
                            (key,),
                        ).fetchone()
                        print(
                            pack(
                                dict(
                                    id=key,
                                    target=target,
                                    gene=json.loads(g),
                                    screen=json.loads(r),
                                    verification=json.loads(v) if v else None,
                                )
                            )
                        )


if __name__ == "__main__":
    main()
