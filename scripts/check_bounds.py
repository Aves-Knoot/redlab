"""Audit every recorded block write, even between protocol samples."""
from pathlib import Path
import json
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def violations(trace, size, scaffold_until):
    for event in trace["entries"]:
        if event["kind"] != "set" or event["state"] in ("minecraft:air", "air"):
            continue
        pos = event["pos"]
        if (any(v < 0 or v >= n for v, n in zip(pos, size, strict=True))
                or (scaffold_until is not None and event["tick"] > scaffold_until and pos[1] == 0)):
            yield event


def inspect(path):
    count = writes = 0
    with ZipFile(path) as z:
        for name in z.namelist():
            prefix, match, filename = name.rpartition("vanilla/")
            if not match or not filename.endswith(".json"):
                continue
            if path.name == "controls.zip":
                # Raw 3×3 controls have no fixture in their deduplicated
                # archive. Count the lever as part of the operating box.
                size = {"ctrl56": [7, 9, 1], "ctrl63": [8, 9, 1]}[filename.split("_")[0]]
                fixture = {"size": size, "id": filename.removesuffix(".json")}
            else:
                fixture = json.loads(z.read(prefix + "fixtures/" + filename))
            protocol = prefix + "protocol.json"
            p = json.loads(z.read(protocol)) if protocol in z.namelist() else {}
            trace = json.loads(z.read(name))
            if trace["source"] != "vanilla" or trace["fixture"] != fixture["id"]:
                raise ValueError(name)
            for event in violations(trace, fixture["size"], p["warmup"] if p.get("scaffold") else None):
                raise ValueError(f"{path.name}/{name} leaves its bounds at {event}")
            count += 1
            writes += sum(e["kind"] == "set" for e in trace["entries"])
    return count, writes


if __name__ == "__main__":
    total = writes = 0
    for path in sorted((ROOT / "evidence").glob("*.zip")) + [ROOT / "records/door/evidence.zip"]:
        n, w = inspect(path)
        if n:
            print(path.name, n, w, flush=True)
            total += n
            writes += w
    if not total:
        raise ValueError("No captures")
    print(f"{total} server traces, {writes} writes checked")
