"""Audit a narrow set of 3x3 control observations. No claim of game validity."""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OFFSETS = json.loads((HERE / "offsets.json").read_bytes())
AIR = "minecraft:air"


def declared_cells(label):
    layout = json.loads((HERE / label / "layout.json").read_bytes())
    return {(x, y, z) for y, layer in enumerate(layout["layers"])
            for z, row in enumerate(layer) for x, c in enumerate(row) if c != "."}


def audit(trace, label, counted):
    """Check stable states and the attached block's input events on the two r0 controls."""
    if (trace.get("source") != "vanilla" or trace.get("mc_version") != "26.3"
            or not {"state", "order", "phase"} <= set(trace.get("levels", []))
            or trace.get("unsupported")
            or not trace.get("entries") or not trace.get("initial")):
        return "untested"
    clicks = trace.get("probe", {}).get("flips", [])
    walkable = trace.get("probe", {}).get("walkable", [])
    ticks = trace.get("ticks", 0)
    if (len(clicks) != 6 or clicks != sorted(set(clicks)) or clicks[0] != 1
            or clicks[-1] > ticks or len(walkable) != ticks + 1
            or any(type(sample) is not bool for sample in walkable)):
        return "untested"

    ports = json.loads((HERE / label / "ports.json").read_bytes())
    lever = tuple(ports["lever"])
    # The first lever is on a floor. The second faces east off the east wall.
    delta = (0, -1, 0) if label == "56" else (-1, 0, 0)
    support = tuple(a + b for a, b in zip(lever, delta))
    beyond = tuple(a + b for a, b in zip(support, delta))
    grid = {(x, y, z): state for x, y, z, state in trace["initial"]}
    if support not in grid:
        return "missing_support"
    if support not in counted:
        return "uncounted_support"
    aperture = {(x, y, 0) for x in range(2, 5) for y in range(3, 6)}
    sightline = {(x, y, z) for x, y, _ in aperture for z in (-3, -2, -1, 1, 2, 3)}

    def stable(is_open):
        if any(grid.get(pos, AIR) != AIR for pos in sightline):
            return "blocked_sightline"
        expected = AIR if is_open else ports["door_state"]
        if any(grid.get(pos, AIR) != expected for pos in aperture):
            return "open_aperture_blocked" if is_open else "closed_aperture_incomplete"
        return None

    initial_issue = stable(False)
    if initial_issue:
        return initial_issue
    ends = [t - 1 for t in clicks[1:]] + [ticks]
    events = iter(trace["entries"])
    event = next(events, None)
    for index, (start, end) in enumerate(zip(clicks, ends)):
        toggled = False
        neighbors = set()
        while event and event["tick"] <= end:
            if event["tick"] < start:
                return "untested"
            p = tuple(event["pos"])
            if event["kind"] == "set":
                grid[p] = event["state"]
            if event["tick"] == start and event["phase"] == "input":
                if event["kind"] == "set" and p == lever:
                    toggled = (grid[p].startswith("minecraft:lever[")
                               and ("powered=true" if index % 2 else "powered=false") in grid[p])
                if event["kind"] == "neighbor" and toggled:
                    neighbors.add(p)
            event = next(events, None)
        if not toggled:
            return "missing_lever_toggle"
        # The cell beyond the attachment catches a missing second broadcast
        # even when the lever's own six direct neighbors were notified.
        if not {support, beyond} <= neighbors:
            return "skipped_support_update"
        issue = stable(index % 2 == 0)
        if issue:
            return issue
        if index % 2 == 0 and not walkable[end]:
            return "open_collision"
    return "pass" if event is None else "untested"


def summarize(results):
    if any(reason not in ("pass", "untested") for reason in results):
        return "fail"
    if len(results) != len(OFFSETS) or "untested" in results:
        return "untested"
    return "pass"


def run(folder, label):
    counted = declared_cells(label)
    ports = json.loads((HERE / label / "ports.json").read_bytes())
    results = []
    for i, offset in enumerate(OFFSETS):
        name = f"ctrl{label}_{i:02}@r0"
        path = folder / (name + ".json")
        expected = [p + d for p, d in zip(ports["source_origin"], offset)]
        trace = json.loads(path.read_bytes()) if path.is_file() else {}
        if trace.get("fixture") == name and trace.get("origin") == expected:
            results.append(audit(trace, label, counted))
        else:
            results.append("untested")
    return {"control": label, "audit": summarize(results), "by_offset": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="vanilla trace directory")
    args = parser.parse_args()
    report = [run(args.directory, label) for label in ("56", "63")]
    print(json.dumps(report, indent=2))
    raise SystemExit(1 if any(r["audit"] == "fail" for r in report)
                     else 2 if any(r["audit"] == "untested" for r in report) else 0)
