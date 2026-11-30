"""Summary of the window-length scan: expected false positives and corrected shares per window.
Usage: python a23_window_summary.py <a21_json> <a21_series_csv> <out_json>"""
import json, sys
import numpy as np
import pandas as pd
r = json.load(open(sys.argv[1])); v = pd.read_csv(sys.argv[2]); m = v[v.source == "main"]
rng = np.random.default_rng(20261201); out = {}
for w in r["windows"]:
    c = r["calibration"][str(w)]; se, sp = c["sens_strict_all"], c["spec_strict_all"]
    f = m[f"flag_{w}"].values; n = len(f); p = f.mean()
    rg = max(0.0, (p + sp - 1) / (se + sp - 1))
    locs = m.location_id.values; ul = np.unique(locs); idx = {l: np.where(locs == l)[0] for l in ul}
    boots = []
    for _ in range(2000):
        s = np.concatenate([idx[l] for l in rng.choice(ul, len(ul))]); boots.append(f[s].mean())
    lo, hi = np.percentile(boots, [2.5, 97.5])
    top = m[m[f"flag_{w}"]].cc.value_counts()
    out[str(w)] = dict(held_out_sens=round(c["sens_mean"], 3), held_out_spec=round(c["spec_mean"], 3),
                       strict=c["strict"], sens=round(se, 3), spec=round(sp, 3), flagged=int(f.sum()), n=int(n),
                       observed_share=round(float(p), 4), observed_ci=[round(float(lo), 4), round(float(hi), 4)],
                       expected_false_positive_share=round(1 - sp, 4),
                       corrected_share=round(float(rg), 4),
                       overlap_with_24h_strict=int((m[f"flag_{w}"] & m.rm24_strict).sum()),
                       top_country_share_of_flags=round(float(top.iloc[0] / top.sum()), 3) if len(top) else None,
                       top_country=top.index[0] if len(top) else None, argmin_within_1h=round(c["argmin_within_1h"], 3))
json.dump(out, open(sys.argv[3], "w"), indent=1)
for w, d in out.items(): print(w, d)
