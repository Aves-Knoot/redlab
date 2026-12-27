"""Normalize the pinned flat Redstonepedia door controls, offline."""

from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def require(test, message):
    if not test:
        raise ValueError(message)


def xyz(value):
    parts = [int(n) for n in value.split()]
    require(len(parts) == 3, "expected three coordinates")
    return parts


def convert(text):
    """Accept the flat one-row-per-layer subset in the pinned source files."""
    meta, rows, palette = {}, {}, {}
    mode = None
    side = 3
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("  "):
            if mode == "palette":
                key, state = line.strip().split()
                require(len(key) == 1 and key != "." and key not in palette, "bad palette key")
                palette[key] = state
            else:
                require(type(mode) is int and mode not in rows, "expected one row per layer")
                rows[mode] = line[2:].replace(" ", ".")
            continue
        key, value = line.split(":", 1)
        if key == "door-size":
            side = int(value)
            require(side in (2, 3), "unknown aperture size")
        elif key == "palette" and not value.strip():
            mode = key
        elif re.fullmatch(r"layer -?\d+", key) and not value.strip():
            mode = int(key.split()[1])
        else:
            require(key in ("name", "origin", "port lever", "port door") and key not in meta,
                    f"bad field {key}")
            meta[key] = value.strip() if key == "name" else xyz(value)
            mode = None
    width = max(map(len, rows.values()))
    layers = [[rows[y].ljust(width, ".")] for y in range(min(rows), max(rows) + 1)]
    base = list(meta["origin"])
    base[1] += min(rows)
    blocks = {(x, y, 0): palette[c] for y, (row,) in enumerate(layers)
              for x, c in enumerate(row) if c != "."}
    ports = {name: [p - b for p, b in zip(meta["port " + name], base)]
             for name in ("door", "lever")}
    lever = blocks[tuple(ports["lever"])]
    require(lever.startswith("minecraft:lever[") and "powered=true" in lever, "lever polarity")
    x, y, z = ports["door"]
    panels = {blocks[(x + dx, y + dy, z)] for dx in range(side) for dy in range(side)}
    require(len(panels) == 1, "inconsistent closed aperture")
    ports.update(
        source_origin=base,
        source_door=meta["port door"],
        source_lever=meta["port lever"],
        lever_powered=True,
        door_state=panels.pop(),
        first_click="open",
        size=[width, len(layers), 1],
        initial_occupied=len(blocks),
        placed=sum(not b.startswith("minecraft:piston_head[") for b in blocks.values()),
    )
    layout = {
        "name": meta["name"].replace("-", "_"),
        "description": "Imported closed Redstonepedia control. Click powered lever to open.",
        "ticks": 1,
        "origin": base,
        "palette": palette,
        "layers": layers,
        "stimuli": [],
    }
    return {"layout": layout, "ports": ports}


def main():
    manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    for label, pin in manifest["designs"].items():
        folder = HERE / label
        raw = (folder / "source.txt").read_bytes()
        require(sha256(raw).hexdigest() == pin["sha256"], f"{label} source hash mismatch")
        for key, value in convert(raw.decode("utf-8")).items():
            (folder / f"{key}.json").write_bytes((json.dumps(value, indent=2) + "\n").encode())


if __name__ == "__main__":
    main()
