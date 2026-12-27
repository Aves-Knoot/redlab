"""Round-trip the automatic open-start stone layout."""

import argparse
from pathlib import Path

import verify as v
from export_sequencer import export_fixture


def export(out):
    f, _ = next(v.cases("release24"))
    v.require(f["name"] == "release24_stone_0", "unexpected export fixture")
    out.mkdir(exist_ok=True, parents=True)
    export_fixture(out, f, "three_release", opened=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    export(parser.parse_args().out)
