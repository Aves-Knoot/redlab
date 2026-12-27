"""Archive the union of campaigns in ID order without databases or machine paths."""
import argparse
from contextlib import closing
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3


def export(db_path, output):
    uri = db_path.resolve().as_uri() + "?mode=ro"
    checksum = hashlib.sha256()
    with closing(sqlite3.connect(uri, uri=True)) as db, output.open("xb") as destination:
        with gzip.GzipFile(filename="", mode="wb", fileobj=destination, mtime=0) as out:
            db.execute("CREATE TEMP TABLE origins AS SELECT id, source, seq FROM provenance ORDER BY source, seq")
            db.execute("CREATE INDEX by_id ON origins(id)")
            n = 0
            for key, target, gene, metrics in db.execute("SELECT * FROM results ORDER BY id"):
                origins = db.execute("SELECT source,seq FROM origins WHERE id=? ORDER BY source", (key,))
                data = [key, target, json.loads(gene), json.loads(metrics), list(origins)]
                line = (json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n").encode()
                out.write(line)
                checksum.update(line)
                n += 1
    print(n, checksum.hexdigest())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("db", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    export(args.db, args.out)
