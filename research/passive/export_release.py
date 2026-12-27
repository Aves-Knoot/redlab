"""Round-trip the automatic open-start stone layout."""

import argparse
from pathlib import Path

import verify as v
from export_sequencer import export_fixture


def export(out, shared=False, thin=False):
    if thin:
        f, _ = next(v.cases("thin_core"))
        v.require(f["name"] == "thin_core_stone_0_direct", "thin export fixture")
        out.mkdir(exist_ok=True, parents=True)
        export_fixture(out, f, "three_thin", opened=True)
        return
    mode = "shared" if shared else "release24"
    f, _ = next(v.cases(mode))
    v.require(
        f["name"] == ("shared_stone_0_direct" if shared else "release24_stone_0"),
        "unexpected export fixture",
    )
    out.mkdir(exist_ok=True, parents=True)
    export_fixture(out, f, "three_shared" if shared else "three_release", opened=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    layout = parser.add_mutually_exclusive_group()
    layout.add_argument("--shared", action="store_true")
    layout.add_argument("--thin", action="store_true")
    args = parser.parse_args()
    export(args.out, args.shared, args.thin)
