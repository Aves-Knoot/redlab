"""Export the closed test fixture, verify format round trips and list materials."""

from pathlib import Path
import string
import subprocess
import json
import verify as v


def source(f):
    w, h, d = f["size"]
    grid = {tuple(b[:3]): b[3] for b in f["blocks"]}
    alphabet = (
        string.ascii_uppercase + string.ascii_lowercase + string.digits + "#$%&*+-=@!"
    )
    states = sorted(set(grid.values()))
    v.require(len(states) <= len(alphabet), "palette overflow")
    keys = dict(zip(states, alphabet[: len(states)], strict=True))
    layers = [
        [
            "".join(keys.get(grid.get((x, y, z)), ".") for x in range(w))
            for z in range(d)
        ]
        for y in range(h)
    ]
    return dict(
        name="three_sequencer",
        description="Java 26.3 closed snapshot. Use quiet placement and preserve powered and extended states.",
        ticks=f["ticks"],
        origin=f["origin"],
        transforms=["r0"],
        stimuli=f["stimuli"],
        palette={k: b.removeprefix("minecraft:") for b, k in keys.items()},
        layers=layers,
    )


def export(out):
    f, _ = next(v.cases("passage"))
    export_fixture(out, f, "three_sequencer")


def export_fixture(out, f, name, *, opened=False):
    src = source(f)
    src["name"] = name
    if opened:
        src["description"] = (
            "Java 26.3 open snapshot. Place with block updates suppressed and preserve signal states."
        )
    v.c.dump(out / "layers.json", src)
    exe = v.BINARY.parent.parent / "redlab"
    for ext in ("schem", "nbt", "litematic"):
        path = out / (("open." if opened else "closed.") + ext)
        subprocess.run([exe, "export", out / "layers.json", path], check=True)
        result = json.loads(subprocess.check_output([exe, "import", path]))
        v.require(
            result["file_size"] == f["size"] and result["occupied"] == len(f["blocks"]),
            "round trip size",
        )
        palette = result["fixture"]["palette"]
        cells = sorted(
            [x, y, z, "minecraft:" + palette[c].removeprefix("minecraft:")]
            for y, layer in enumerate(result["fixture"]["layers"])
            for z, line in enumerate(layer)
            for x, c in enumerate(line)
            if c != "."
        )
        v.require(cells == f["blocks"], "round trip state")
    v.c.dump(out / "materials.json", result["materials"])


if __name__ == "__main__":
    export(Path(__file__).resolve().parents[2] / "discoveries/three-sequencer")
