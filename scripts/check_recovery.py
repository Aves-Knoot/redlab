"""Test alternative two-repeater completions independently on Minecraft."""

from campaign import Worker, controls, save, read, refs_verify, require, ROOT
import argparse
from pathlib import Path
import json
from zipfile import ZipFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True)
    with ZipFile(ROOT / "evidence/controls.zip") as z:
        reference = json.loads(z.read("results.json"))["results"]
    w = Worker()
    edits = controls("rp63")[0]
    summary = []
    try:
        for delay in range(1, 4):
            d = out / f"delay-{delay}"
            d.mkdir()
            g = {
                "edits": [
                    e for e in edits if f"delay={delay if e[0] == 4 else 5 - delay}," in e[-1]
                ]
            }
            require(len(g["edits"]) == 2, "Wrong pair")
            r = w.evaluate(("rp63", [g], True))[0]
            artifact = r.pop("artifact")
            save(d / "candidate.json", dict(gene=g, screen=r, artifact=artifact))
            stats = refs_verify(
                d,
                "rp63",
                artifact,
                r,
                replay=args.replay / f"delay-{delay}.zip" if args.replay else None,
            )
            results = read(d / "results.json")["results"]
            stats["delays"] = [delay, 5 - delay]
            stats["same_power_as_original"] = sum(
                v["power_sha256"] == reference[k.replace("editrp", "ctrl")]["power_sha256"]
                for k, v in results.items()
            )
            summary.append(stats)
            save(out / "summary.json", summary)
            print(stats, flush=True)
    finally:
        w.close()


if __name__ == "__main__":
    main()
