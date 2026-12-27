"""Produce a compact package of experimental evidence. Never include the JVM or game jar."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile


def archive(run, destination):
    rows = json.loads((run / "results.json").read_bytes())
    if not rows or any(r["status"] != "valid_for_test" or r.get("divergence") is not None for r in rows):
        raise ValueError("Requires a passing differential test")
    files = ["build.schem", "protocol.json", "results.json"]
    for row in rows:
        name = row["fixture"] + ".json"
        if name != Path(name).name:
            raise ValueError("invalid fixture name")
        files.extend(f"{folder}/{name}" for folder in ("fixtures", "engine", "vanilla"))
    for optional in ("provenance.json", "build.litematic", "build.nbt", "materials.json", "README.md"):
        if (run / optional).is_file():
            files.append(optional)
    hashes = {}
    log = (run / "capture.log").read_text()
    keep = ("Minecraft ", "captured ", "entries by ", "agent patched:")
    with zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED) as out:
        for name in files:
            data = (run / name).read_bytes()
            hashes[name] = hashlib.sha256(data).hexdigest()
            out.writestr(name, data)
        out.writestr("capture-summary.txt", "\n".join(s for s in log.splitlines() if s.startswith(keep)) + "\n")
        out.writestr("sha256.json", json.dumps(hashes, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("destination", type=Path)
    a = parser.parse_args()
    archive(a.run, a.destination)
