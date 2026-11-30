"""Location-cluster bootstrap (10,000 resamples of locations, seeds 1..10) for running-mean shares:
main random sample (overall) and census (by country). Writes results/a9_cluster_ci.json"""
import json, sys
import numpy as np, pandas as pd

def cluster_share(t, col, seed, n=10000):
    g = t.groupby("location_id")[col].agg(["sum", "size"])
    s, m = g["sum"].to_numpy(float), g["size"].to_numpy(float)
    rng = np.random.default_rng(seed); idx = rng.integers(0, len(g), (n, len(g)))
    b = s[idx].sum(1) / m[idx].sum(1)
    return [float(s.sum() / m.sum()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]

main = pd.read_csv("results/a2_main_15000_series.csv"); cen = pd.read_csv("results/a8_census_TH_TR_CL_AU_AE_series.csv")
out = {"main": {}, "census": {}}
for col in ("rm_strict", "rm_lenient"):
    runs = [cluster_share(main, col, s) for s in range(1, 11)]
    out["main"][col] = dict(share=runs[0][0], ci_lo=[min(r[1] for r in runs), max(r[1] for r in runs)],
                            ci_hi=[min(r[2] for r in runs), max(r[2] for r in runs)])
    for cc, sub in cen.groupby("cc"):
        runs = [cluster_share(sub, col, s) for s in range(1, 11)]
        out["census"].setdefault(cc, {})[col] = dict(share=runs[0][0], ci=[float(np.mean([r[1] for r in runs])), float(np.mean([r[2] for r in runs]))],
                                                    series=int(len(sub)), locations=int(sub.location_id.nunique()))
json.dump(out, open("results/a9_cluster_ci.json", "w"), indent=1); print(json.dumps(out, indent=1))
