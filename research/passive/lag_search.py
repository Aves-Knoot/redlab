"""Can the third input follow the other two with only a fixed delay?"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product, batched
from pathlib import Path
from reduce_coupled import make, POS, batch, v


def trial(key, lag, close):
    d = make([])
    d["route"] = {
        "from": 80 if close else 0,
        "to": 123 if close else 80,
        "clocked": 56,
        "limit": 850,
        "depth": 16,
        "linked": True,
        "delayed": [POS[key], lag],
        "controls": [POS[k] for k in reversed("KHF") if k != key],
    }
    return d


def run(root, workers):
    root.mkdir(parents=True)
    result = []

    def test(key):
        d = trial(*key)
        return batch([d])[0]

    with ThreadPoolExecutor(workers) as pool:
        for chunk in batched(product("FHK", range(7), (True, False)), workers):
            if (root / "STOP").exists():
                raise SystemExit("STOP")
            for (key, lag, close), r in zip(chunk, pool.map(test, chunk), strict=True):
                v.require(r["status"] in ("miss", "reached"), "lag trial failed")
                result.append(dict(delayed=key, lag=lag, close=close, result=r))
                print(len(result), key, lag, close, r["status"], flush=True)
    v.c.dump(root / "lag_search.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--workers", type=int, default=2, choices=range(1, 9))
    args = p.parse_args()
    run(args.out, args.workers)
