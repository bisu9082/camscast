"""Misclassification-corrected prevalence (Rogan-Gladen) with a joint bootstrap.

Prevalence from the main sample (location-cluster resampling) and sensitivity/specificity from the
1,110 reference series (series resampling) are resampled independently.
Usage: python a18_corrected_prevalence.py <series_csv> <validation_series_csv> <out_json>
"""
import json
import sys

import numpy as np
import pandas as pd


def rg(p, se, sp):
    return np.clip((p + sp - 1) / (se + sp - 1), 0, 1)


def main(series_csv, val_csv, out, n=10000):
    t = pd.read_csv(series_csv)
    v = pd.read_csv(val_csv)
    rng = np.random.default_rng(20261201)
    locs = t.location_id.unique()
    g = t.groupby("location_id")
    res = {}
    for r in ("strict", "lenient"):
        cnt = g[f"rm_{r}"].sum().reindex(locs).values
        size = g.size().reindex(locs).values
        p0 = cnt.sum() / size.sum()
        se0, sp0 = v[f"syn_{r}"].mean(), 1 - v[f"obs_{r}"].mean()
        boots = []
        for _ in range(n):
            i = rng.integers(0, len(locs), len(locs))
            p = cnt[i].sum() / size[i].sum()
            j = rng.integers(0, len(v), len(v))
            k = rng.integers(0, len(v), len(v))
            boots.append(rg(p, v[f"syn_{r}"].values[j].mean(), 1 - v[f"obs_{r}"].values[k].mean()))
        res[r] = {"observed": float(p0), "sensitivity": float(se0), "specificity": float(sp0),
                  "corrected": float(rg(p0, se0, sp0)),
                  "corrected_ci": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]}
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
