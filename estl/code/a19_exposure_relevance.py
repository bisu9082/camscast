"""What a 24-h running mean does to peaks and timing.

(1) Reference series of the main sample (multi-pollutant PM series in the US and Europe, taken as hourly):
    for each series, the ratio of the 99th percentile and of the monthly maximum of its 24-h trailing mean
    (min_periods=18) to those of the hourly series, and the lag (h) that maximises the correlation between
    the hourly series and the running mean.
(2) ACT Civic, September 2026: the agency's 1-h PM2.5 and PM10 against the archived series.
Usage: python a19_exposure_relevance.py <cache_dir> <series_csv> <act_csv> <openaq_csv> <out_json>
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a2_detect import EU  # noqa: E402

LAGS = range(0, 37)


def best_lag(h, m):
    """Lag L (h) maximising corr(h_t, m_{t+L})."""
    rs = [h.corr(m.shift(-L)) for L in LAGS]
    return int(LAGS[int(np.nanargmax(rs))]) if np.isfinite(rs).any() else None


def describe(h, m):
    ok = h.notna() & m.notna()
    if ok.sum() < 200:
        return None
    return dict(p99_ratio=float(m[ok].quantile(0.99) / h[ok].quantile(0.99)),
                max_ratio=float(m[ok].max() / h[ok].max()), lag_h=best_lag(h, m))


def boot_median(v, n=10000, seed=1):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    r = np.random.default_rng(seed)
    b = np.median(r.choice(v, (n, len(v))), axis=1)
    return [float(np.median(v)), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5)), int(len(v))]


def main(cache, series_csv, act_csv, oaq_csv, out):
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
            h = g.set_index("t").value.sort_index()
            h = h[~h.index.duplicated()].resample("1h").mean()
            m = h.rolling(24, min_periods=18).mean()
            r = describe(h, m)
            if r and h.quantile(0.99) > 0:
                rows.append(dict(location_id=int(l), parameter=par, **r))
    v = pd.DataFrame(rows)
    res = {"reference": {k: boot_median(v[k]) for k in ("p99_ratio", "max_ratio", "lag_h")}}
    res["reference"]["share_lag_9_to_14"] = float(v.lag_h.between(9, 14).mean())
    a = pd.read_csv(act_csv, parse_dates=["t"]).set_index("t")
    a = a[~a.index.duplicated()]
    o = pd.read_csv(oaq_csv)
    res["act_civic"] = {}
    for par, col in (("pm25", "pm2_5_1_hr"), ("pm10", "pm10_1_hr")):
        oo = o[o.parameter == par].copy()
        oo["t"] = pd.to_datetime(oo.datetime, utc=True, errors="coerce")
        oo = oo.dropna(subset=["t"]).set_index("t").value
        oo = oo[~oo.index.duplicated()].sort_index()
        h = a[col].astype(float)
        j = pd.concat([h, oo], axis=1, keys=["h", "arch"]).dropna()
        res["act_civic"][par] = dict(n=int(len(j)), max_1h=float(j.h.max()), max_archive=float(j.arch.max()),
                                     p99_1h=float(j.h.quantile(0.99)), p99_archive=float(j.arch.quantile(0.99)),
                                     lag_h=best_lag(j.h, j.arch))
    v.to_csv(out.replace(".json", "_series.csv"), index=False)
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:6])
