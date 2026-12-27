"""Audit redstone-sim's results and compare translated Tickwright races."""
import gzip
import json
from pathlib import Path


def winner(trace_path):
    with gzip.open(trace_path, "rt") as f:
        trace = json.load(f)
    blocks = {tuple(p[:3]): p[3] for p in trace["initial"]}
    for entry in trace["entries"]:
        if entry["kind"] == "set":
            blocks[tuple(entry["pos"])] = entry["state"]
    (result,) = [
        (pos, state)
        for pos, state in blocks.items()
        if state.startswith("minecraft:piston[") and "extended=true" in state
    ]
    return trace["origin"], result


def main():
    root = Path("tickwright/traces/26.3")
    expected = Path("tickwright/crates/engine/tests/expected.txt")
    required = dict(
        line.split() for line in expected.read_text().splitlines()
        if line.strip() and not line.startswith("#")
    )
    captures = list(root.glob("*.json.gz"))
    families = {p.name.split("@")[0] for p in captures}
    if families != required.keys() or set(required.values()) != {"order"}:
        raise SystemExit("Tickwright's coverage requirements have changed")
    print(f"{len(families)} fixture families require ordered replay ({len(captures)} captures)")

    report = json.loads(Path("rs-results.json").read_text())
    results = report["results"]
    runs = {r["id"] for r in results}
    skipped = sum(count for _, count in report["skipped"])
    if len(runs) != len(results) or len(runs) + skipped != len(captures):
        raise SystemExit("Duplicate or missing captures")
    order = 0
    for r in results:
        if r.get("crash") or any(value is not None for value in r["diff"].values()):
            raise SystemExit(f"Mismatch in {r['id']}")
        if "order" in r.get("levels", ["order"]) and "order" in r["diff"]:
            order += 1
    print(f"{len(runs)} matches, {order} order checks, {skipped} skips")

    changed = 0
    for orientation in ("r0", "r90", "r180", "r270", "mr0", "mr90", "mr180", "mr270"):
        names = [f"dust_piston_race_{letter}@{orientation}" for letter in "ab"]
        if any(name not in runs for name in names):
            raise SystemExit(f"Unmatched capture pair at {orientation}")
        a, b = [winner(root / f"{name}.json.gz") for name in names]
        print(orientation, a, b)
        changed += a[1] != b[1]
    print(f"{changed}/8 translated races switched winners")


if __name__ == "__main__":
    main()
