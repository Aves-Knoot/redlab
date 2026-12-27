"""Click an electrically isolated switch behind the detector, with the door left alone."""

from itertools import product
from rig import require
from forked import fixture
import returning


def cases(lever):
    for site, shield in product(range(2), ("air", "stone", "white_wool")):
        f = fixture(lever, site, True, "internal", 120, 1)
        name = f"disturb_{site}_{shield}"
        f.update(name=name, id=name + "@r0", size=[6, 9, 5])
        f["blocks"].extend(
            [[5, 0, 3, lever("wall", "north", False)], [5, 0, 4, "minecraft:stone"]]
        )
        if shield != "air":
            f["blocks"].append([5, 0, 1, "minecraft:" + shield])
        f["blocks"].sort()
        for e in f["stimuli"]:
            e["pos"] = [5, 0, 3]
        yield f, []


def compare(f, java, sim):
    row = returning.compare(f, java, sim)
    for key, tr in (("java", java), ("simulation", sim)):
        writes = [e for e in tr["entries"] if e["kind"] == "set" and e["pos"][2] == 0]
        require(all(e["pos"] != [5, 6, 0] for e in writes), "door lever changed")
        row[key]["door_writes"] = len(writes)
        row[key]["sensor_activations"] = [
            e["tick"]
            for e in writes
            if e["pos"] == [5, 0, 0] and "phase=active" in e["state"]
        ]
    return row
