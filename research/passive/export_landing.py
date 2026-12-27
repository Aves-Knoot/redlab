"""Package the closed, two-input stone test rig and exact scripted actions."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile
import verify as v
from export_sequencer import export_fixture


def package(out):
    fixture, _ = next(v.cases("landing"))
    v.require(fixture["name"] == "landing_stone_0_0", "unexpected fixture")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        export_fixture(folder, fixture, "landing_stone")
        with ZipFile(out, "w", ZIP_DEFLATED) as z:
            for path in sorted(folder.iterdir()):
                z.write(path, path.name)
            z.write(v.HERE.parents[1] / "docs" / "INTERLOCK.md", "README.md")
            z.write(v.HERE / "landing.json", "verification.json")
            z.write(
                v.HERE.parents[1] / "evidence" / "exchange-landing.zip", "evidence.zip"
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    package(parser.parse_args().out)
