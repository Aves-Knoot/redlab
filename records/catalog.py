"""Validate, inspect and merge user-maintained Java benchmark snapshots offline."""

import argparse
import json
import math
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

DATABASE = Path(__file__).with_name("benchmarks.json")
FIELDS = set("""
id category objective scope minecraft_version checked_utc established creators
sources dimensions volume block_count opening_gt closing_gt entities_required
special_mechanics directional locational survival restrictions download verification notes
""".split())
SCOPES = ("historical", "all_time", "release", "control")
METRICS = ("volume", "block_count", "opening_gt", "closing_gt")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pairs(entries):
    obj = {}
    for key, value in entries:
        require(key not in obj, f"repeated key {key}")
        obj[key] = value
    return obj


def string(value):
    return isinstance(value, str) and bool(value.strip())


def url(value):
    require(string(value) and not re.search(r"\s", value), "invalid URL")
    parsed = urlsplit(value)
    require(parsed.scheme in ("http", "https") and parsed.hostname, "invalid source URL")


def validate(row):
    require(isinstance(row, dict), "expected an object")
    require(row.keys() == FIELDS, f"missing or unexpected keys {sorted(row.keys() ^ FIELDS)}")
    for key in ("id", "category"):
        require(string(row[key]) and re.fullmatch("[a-z0-9][a-z0-9.-]*", row[key]), key)
    require(row["scope"] in SCOPES, "unknown scope")
    require(row["verification"] in ("documented", "conflict"), "invalid evidence status")
    require(string(row["notes"]), "missing notes")
    version = row["minecraft_version"]
    require(version is None or string(version), "invalid version")
    if row["scope"] == "release":
        require(version and re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,2}", version), "exact release required")
    for key in ("checked_utc", "established"):
        if key == "established" and row[key] is None:
            continue
        require(string(row[key]) and date.fromisoformat(row[key]).isoformat() == row[key], key)
    require(not row["established"] or row["established"] <= row["checked_utc"], "date order")
    for key in ("creators", "sources", "special_mechanics", "restrictions"):
        items = row[key]
        if items is None and key == "special_mechanics":
            continue
        require(isinstance(items, list) and all(map(string, items)), key)
        require(len(set(items)) == len(items), f"duplicate in {key}")
    require(row["sources"], "source required")
    for source in row["sources"]:
        url(source)
    if row["download"] is not None:
        url(row["download"])
    for key in ("entities_required", "directional", "locational", "survival"):
        require(row[key] is None or type(row[key]) is bool, key)
    for tag, key in (("entityless", "entities_required"), ("not-locational", "locational"),
                     ("not-directional", "directional")):
        if tag in row["restrictions"]:
            require(row[key] is False, f"inconsistent {tag}")
    for key in METRICS:
        value = row[key]
        minimum = 0 if key.endswith("_gt") else 1
        require(value is None or (type(value) is int and value >= minimum), key)
    objective = row["objective"]
    require(objective in METRICS and row[objective] is not None, "missing objective value")
    dims = row["dimensions"]
    if dims is not None:
        require(isinstance(dims, list) and len(dims) == 3
                and all(type(n) is int and n > 0 for n in dims), "dimensions")
        require(math.prod(dims) == row["volume"], "volume disagrees with dimensions")
    if row["block_count"] is not None and row["volume"] is not None:
        require(row["block_count"] <= row["volume"], "block count exceeds volume")


def read(path):
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs)
    require(isinstance(data, list) and data, f"{path} needs a nonempty JSON array")
    for i, row in enumerate(data):
        try:
            validate(row)
        except ValueError as error:
            raise ValueError(f"{path} row {i+1}: {error}") from error
    require(len({row["id"] for row in data}) == len(data), f"duplicate id in {path}")
    return data


def merge(base, additions, output):
    rows = read(base) + read(additions)
    require(len({row["id"] for row in rows}) == len(rows), "duplicate id across files")
    # Exclusive creation keeps both inputs and all previous exports intact.
    with output.open("x", encoding="utf-8") as dest:
        json.dump(rows, dest, indent=2, ensure_ascii=False)
        dest.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DATABASE)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("check")
    view = sub.add_parser("list")
    view.add_argument("--category")
    view.add_argument("--release", help="only exact release snapshots, e.g. 26.3")
    add = sub.add_parser("import")
    add.add_argument("additions", type=Path)
    add.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "import":
            merge(args.db, args.additions, args.output)
            print(f"Wrote {args.output}")
            return
        rows = read(args.db)
        if args.action == "check":
            print(f"{len(rows)} structurally valid rows. No Minecraft tests performed.")
            return
        for row in rows:
            if args.category and args.category != row["category"]:
                continue
            if args.release and (row["scope"] != "release" or row["minecraft_version"] != args.release):
                continue
            print(json.dumps(row, ensure_ascii=False))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
