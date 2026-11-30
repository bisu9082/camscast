"""Assemble a sample from the per-location cache written by a1_sample_fetch.py, streaming to disk.
Usage: python a1b_assemble.py N SEED"""
import glob, gzip, json, os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "data")
n, seed = sys.argv[1], sys.argv[2]
files = sorted(glob.glob(os.path.join(DATA, f"cache_{n}_{seed}", "*.pkl")))
man = {"n_sample": int(n), "seed": int(seed), "n_cached": len(files), "locations": {}}
out = os.path.join(DATA, f"pilot_pm_{n}_{seed}.csv.gz"); first = True; rows = 0
with gzip.open(out, "wt") as fh:
    for f in files:
        loc, ym, d = pd.read_pickle(f)
        man["locations"][int(loc)] = dict(month=list(ym) if ym else None, pm_rows=0 if d is None else int(len(d)))
        if d is not None and len(d):
            d.to_csv(fh, index=False, header=first); first = False; rows += len(d)
json.dump(man, open(os.path.join(DATA, f"pilot_manifest_{n}_{seed}.json"), "w"), indent=1)
print("cached", len(files), "rows", rows)
