"""Read-only regression suite for door acceptance, with labeled in-memory faults."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EVIDENCE = ROOT / "evidence"
sys.path.insert(0, str(HERE.parent))
from redstonepedia import audit as control

AIR = "minecraft:air"
STONE = "minecraft:stone"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def shot(archive, label, i):
    """Restore the original vanilla bytes of an unrotated, three-cycle control."""
    key = f"ctrl{label}_{i:02}@r0"
    mapping = json.loads(archive.read("representatives.json"))
    row = json.loads(archive.read("results.json"))["results"][key]
    trace = json.loads(archive.read("vanilla/" + mapping[key] + ".json"))
    xyz = [v-d for v, d in zip(control.OFFSETS[i], [2, 3, 0])]
    require(row["origin"] == xyz and row["match"], "Wrong capture identity")
    trace.update(fixture=key, origin=xyz)
    raw = json.dumps(trace, separators=(",", ":")).encode() + b"\n"
    require(sha256(raw).hexdigest() == row["vanilla_sha256"], f"Bad capture {key}")
    return trace


def witness(trace, label, counted):
    """A stronger position-specific check on both unrotated imported layouts."""
    result = control.audit(trace, label, counted)
    if result != "pass":
        return result
    lever, support = ((3, 8, 0), (3, 7, 0)) if label == "56" else ((7, 8, 0), (6, 8, 0))
    # In these two controls the first twelve input neighbor events form two
    # consecutive sweeps. Other attachments can interleave recursive updates.
    deltas = [(-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1)]
    sweep = [tuple(a+b for a, b in zip(lever, d)) for d in deltas]
    for tick in trace["probe"]["flips"]:
        positions = [tuple(e["pos"]) for e in trace["entries"] if e["tick"] == tick
                     and e["phase"] == "input" and e["kind"] == "neighbor"]
        if positions[:12] != sweep*2:
            if positions[:11] == (sweep*2)[:sweep.index(support)] + (sweep*2)[sweep.index(support)+1:]:
                return "first_support_notification_missing"
            return "unexpected_input_order"
    return result


def remove_first_notification(trace, support):
    for i, e in enumerate(trace["entries"]):
        if (e["tick"] == 1 and e["kind"] == "neighbor" and e["phase"] == "input"
                and tuple(e["pos"]) == support):
            del trace["entries"][i]
            return
    raise ValueError("No support notification to remove")


def blocked_at_open(trace):
    """Leave the open endpoint wrong in one otherwise complete observation."""
    endpoint = trace["probe"]["flips"][1]-1
    events = trace["entries"]
    i = next(i for i, e in enumerate(events) if e["tick"] > endpoint)
    events.insert(i, dict(kind="set", tick=endpoint, phase="block_entities",
                          pos=[3, 4, 0], state=STONE))


def location(rows):
    """Classify a fixed design/interval/transform, preserving gaps even after rejection."""
    expected = {tuple(o) for o in control.OFFSETS}
    seen = {}
    for offset, result in rows:
        key = tuple(offset)
        require(key in expected and key not in seen, "duplicate or unexpected position")
        seen[key] = result
    values = [seen.get(tuple(o), "untested") for o in control.OFFSETS]
    status = control.summarize(values)
    failures = [result for result in values if result not in ("pass", "untested")]
    single = values.count("pass") == 1 and len(failures) == len(expected)-1
    return dict(status=status, by_result=dict(Counter(values)), only_one_offset=single)


def imported():
    observed, synthetic = {}, {}
    with ZipFile(EVIDENCE / "controls.zip") as z:
        for label in ("56", "63"):
            counted = control.declared_cells(label)
            original, altered = [], []
            for i, offset in enumerate(control.OFFSETS):
                trace = shot(z, label, i)
                original.append((offset, witness(trace, label, counted)))
                if label == "63":
                    if i:
                        blocked_at_open(trace)
                    altered.append((offset, witness(trace, label, counted)))
            observed[label] = location(original)
            require(observed[label]["status"] == "pass", "positive control rejection")
            if altered:
                synthetic["location"] = location(altered)
                synthetic["location_without_last"] = location(altered[:-1])
                synthetic["first_offset_only"] = location(altered[:1])
        trace = shot(z, "63", 0)
        support = (6, 8, 0)
        # Replace the counted support with a different, unoccupied in-box cell.
        hidden = counted - {support} | {(0, 8, 0)}
        require(len(hidden) == len(counted) and hidden != counted, "bad support swap")
        synthetic["support"] = dict(reported_cells=len(hidden), actual_cells=len(counted),
                                   excluded=list(support), substituted=[0, 8, 0],
                                   reason=witness(trace, "63", hidden))
        remove_first_notification(trace, support)
        synthetic["lever"] = dict(weak_check=control.audit(trace, "63", counted),
                                 reason=witness(trace, "63", counted))
        trace.pop("levels")
        synthetic["incomplete_trace"] = witness(trace, "63", counted)
    return observed, synthetic


def sightline(intervals=(20, 28), indices=(0, 1)):
    """Use the physical plain-panel door's actual two-sided sightlines."""
    report = []
    for interval in intervals:
        with ZipFile(EVIDENCE / f"plain{interval}.zip") as z:
            hashes = json.loads(z.read("sha256.json"))
            for idx in indices:
                origin = ([0, 100, 0], [15, 100, -1])[idx]
                key = f"plain_three_{interval}_{idx}@r0"
                path = f"vanilla/{key}.json"
                raw = z.read(path)
                require(sha256(raw).hexdigest() == hashes[path], key)
                t = json.loads(raw)
                require(t["fixture"] == key and t["origin"] == origin and t["source"] == "vanilla"
                        and t["mc_version"] == "26.3" and t["ticks"] == 440+24*interval, key)
                grid = {tuple(b[:3]): b[3] for b in t["initial"]}
                face = {(x, y, 3) for x in range(2, 5) for y in range(3, 6)}
                front = {(x, y, z) for x, y, _ in face for z in (4, 5, 6)}
                rear = {(x, y, z) for x, y, _ in face for z in (0, 1, 2)}
                backing = {(x, y, 2): "minecraft:honey_block" if x == 2 else "minecraft:slime_block"
                           for x in range(2, 5) for y in (4, 5)}
                writes = iter(e for e in t["entries"] if e["kind"] == "set")
                e = next(writes, None)
                failures = 0
                for edge in range(24):
                    tick = 440+(edge+1)*interval
                    while e and e["tick"] <= tick:
                        p = tuple(e["pos"])
                        if e["state"] == AIR:
                            grid.pop(p, None)
                        else:
                            grid[p] = e["state"]
                        e = next(writes, None)
                    if edge % 2 == 0:
                        require(all(grid[p] == STONE for p in face) and front.isdisjoint(grid), key)
                        obscured = {p: grid[p] for p in rear & grid.keys()}
                        require(obscured == backing, "unexpected obstructions")
                        failures += bool(obscured)
                    else:
                        require((front | face | rear).isdisjoint(grid), key)
                report.append(dict(fixture=key, first_closed_tick=440+interval, rear_blocked=failures,
                                   open_clear=12, reason="blocked_rear_sightline"))
    return report


def direction():
    """A mixed pass/fail matrix is not evidence of location dependence."""
    groups = {}
    with ZipFile(EVIDENCE / "door-variants.zip") as z:
        for row in json.loads(z.read("three_direct/results.json")):
            name = row["fixture"]
            transform = name.split("@")[1]
            trace = json.loads(z.read("three_direct/vanilla/" + name + ".json"))
            require(row["divergence"] is None and row["engine"] == row["vanilla"]
                    and trace["fixture"] == name and trace["origin"] == row["origin"]
                    and trace["source"] == "vanilla" and trace["mc_version"] == "26.3", name)
            axis = (0, 1, 2) if transform.endswith(("90", "270")) else (2, 1, 0)
            cell = next((b[-1] for b in trace["initial"] if tuple(b[:3]) == axis), AIR)
            for event in trace["entries"]:
                if event["tick"] > 20:
                    break
                if event["kind"] == "set" and tuple(event["pos"]) == axis:
                    cell = event["state"]
            require((cell == AIR and row["status"] == "valid_for_test") or
                    (cell == STONE and row["status"] == "invalid"), name)
            groups.setdefault(transform, {})[tuple(row["origin"])] = row["status"]
    require(len(groups) == 8 and all(set(group) == {(0, 100, 0), (15, 100, -1)}
            and len(set(group.values())) == 1 for group in groups.values()), "position behavior changed")
    return {t: next(iter(group.values())) for t, group in groups.items()}


def report():
    observed, synthetic = imported()
    return dict(vanilla=dict(plain=sightline(), three_direct=direction(), imported=observed),
                synthetic=synthetic)


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2))
