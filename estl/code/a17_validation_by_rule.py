"""Independent validation of both rules on the reference series of the main sample.

a2_detect.py stored the synthetic-mean flag for the lenient rule only. This script recomputes the
features of each reference series and of its 24-h trailing mean (min_periods=18) from the cached
archive files and reports sensitivity and specificity for the strict and the lenient rule.
Usage: python a17_validation_by_rule.py <cache_dir> <series_csv> <out_json>
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a2_detect import EU, RULES, boot_share, features, rm_flag  # noqa: E402


def main(cache, series_csv, out):
    t = pd.read_csv(series_csv)
    ref = t[t.multipollutant & (t.cc.isin(EU) | (t.cc == "US"))]
    keys = set(zip(ref.location_id, ref.sensors_id, ref.parameter))
    rows = []
    for loc in sorted(ref.location_id.unique()):
        _, _, d = pd.read_pickle(os.path.join(cache, f"{loc}.pkl"))
        d = d.copy()
        d["t"] = pd.to_datetime(d.datetime, utc=True, errors="coerce")
        d = d.dropna(subset=["t", "value"])
        d = d[(d.value >= 0) & (d.value < 5000)]
        for (l, sid, par), g in d.groupby(["location_id", "sensors_id", "parameter"]):
            if (int(l), int(sid), par) not in keys:
                continue
            s = g.set_index("t").value.sort_index()
            s = s[~s.index.duplicated()].resample("1h").mean()
            f = features(s)
            syn = features(s.rolling(24, min_periods=18).mean())
            rows.append({"location_id": int(l), "sensors_id": int(sid), "parameter": par,
                         **{f"obs_{r}": rm_flag(f, r) for r in RULES},
                         **{f"syn_{r}": rm_flag(syn, r) for r in RULES}})
    v = pd.DataFrame(rows)
    res = {"n_ref_series": int(len(v)), "n_expected": int(len(ref))}
    for r in RULES:
        res[r] = {"sensitivity": boot_share(v[f"syn_{r}"].values), "specificity": boot_share(~v[f"obs_{r}"].values)}
    v.to_csv(out.replace(".json", "_series.csv"), index=False)
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
