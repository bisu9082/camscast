"""Window-length scan: can running means of other lengths (3-48 h) be detected, and are there any?

For a trailing w-hour mean x of hourly values h, x_t - x_{t-1} = (h_t - h_{t-w})/w, so increments are
negatively correlated at lag w. Feature per series: r_k = corr(dx_t, dx_{t-k}) for k = 2..48 and acf1.
(1) Calibration: for each window w in W, reference series (multi-pollutant PM series in the US and Europe,
    taken as hourly) are negatives and their w-hour trailing means (at least 75% of hours) positives.
    Thresholds (r_w <= a, acf1 >= b) are chosen by Youden's index on one half and tested on the other,
    over 10 random splits. Window identification: argmin_k r_k for each synthetic series.
(2) Application: the per-window rules (the strictest thresholds over the 10 splits) are applied to every
    series of the main sample and of the census.
Usage: python a21_window_scan.py <main_cache> <census_cache> <main_series_csv> <census_series_csv> <out_json>
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a2_detect import EU  # noqa: E402

K = list(range(2, 49))
W = [3, 6, 8, 12, 24, 48]
A = np.round(np.arange(-0.50, 0.101, 0.02), 2)
B = np.round(np.r_[np.arange(0.50, 0.991, 0.01), 0.995], 3)


def profile(s):
    """r_k for k in K and acf1 of an hourly series on a complete grid; None if too short."""
    if s.notna().sum() < 20 * 24 * 0.6:
        return None
    dx = s.diff()
    r = [dx.corr(dx.shift(k)) for k in K]
    a1 = s.corr(s.shift(1))
    if not np.isfinite(a1) or not np.all(np.isfinite(r)):
        return None
    return np.array(r), float(a1)


def hourly(g):
    s = g.set_index("t").value.sort_index()
    return s[~s.index.duplicated()].resample("1h").mean()


def series_from_cache(path, keys):
    """Yield ((location_id, sensors_id, parameter), hourly series) for the requested keys."""
    locs = sorted({k[0] for k in keys})
    for loc in locs:
        f = os.path.join(path, f"{loc}.pkl")
        if not os.path.exists(f):
            continue
        _, _, d = pd.read_pickle(f)
        if d is None or not len(d):
            continue
        d = d.copy()
        d["t"] = pd.to_datetime(d.datetime, utc=True, errors="coerce")
        d = d.dropna(subset=["t", "value"])
        d = d[(d.value >= 0) & (d.value < 5000)]
        for (l, sid, par), g in d.groupby(["location_id", "sensors_id", "parameter"]):
            k = (int(l), int(sid), par)
            if k in keys:
                yield k, hourly(g)


def rule(r, a1, w, a, b):
    return r[K.index(w)] <= a and a1 >= b


def youden(neg, pos, w):
    best = (-1, None, None)
    rn = np.array([p[0][K.index(w)] for p in neg]); an = np.array([p[1] for p in neg])
    rp = np.array([p[0][K.index(w)] for p in pos]); ap = np.array([p[1] for p in pos])
    for a in A:
        for b in B:
            j = ((rp <= a) & (ap >= b)).mean() - ((rn <= a) & (an >= b)).mean()
            if j > best[0] + 1e-12:
                best = (j, float(a), float(b))
    return best[1], best[2]


def main(main_cache, census_cache, main_csv, census_csv, out):
    tm, tc = pd.read_csv(main_csv), pd.read_csv(census_csv)
    ref = tm[tm.multipollutant & (tm.cc.isin(EU) | (tm.cc == "US"))]
    rkeys = set(zip(ref.location_id, ref.sensors_id, ref.parameter))
    neg, pos = [], {w: [] for w in W}
    for k, s in series_from_cache(main_cache, rkeys):
        p = profile(s)
        syn = {w: profile(s.rolling(w, min_periods=int(np.ceil(0.75 * w))).mean()) for w in W}
        if p is None or any(v is None for v in syn.values()):
            continue
        neg.append(p)
        for w in W:
            pos[w].append(syn[w])
    n = len(neg)
    rng = np.random.default_rng(20261201)
    calib = {}
    for w in W:
        splits = []
        for seed in range(10):
            idx = rng.permutation(n); tr, te = idx[: n // 2], idx[n // 2:]
            a, b = youden([neg[i] for i in tr], [pos[w][i] for i in tr], w)
            sens = float(np.mean([rule(*pos[w][i], w, a, b) for i in te]))
            spec = float(np.mean([not rule(*neg[i], w, a, b) for i in te]))
            splits.append(dict(seed=seed, a=a, b=b, sensitivity=sens, specificity=spec))
        a_s, b_s = min(s["a"] for s in splits), max(s["b"] for s in splits)
        ident = [K[int(np.argmin(p[0]))] for p in pos[w]]
        calib[w] = dict(splits=splits, strict=dict(a=a_s, b=b_s),
                        sens_mean=float(np.mean([s["sensitivity"] for s in splits])),
                        spec_mean=float(np.mean([s["specificity"] for s in splits])),
                        sens_strict_all=float(np.mean([rule(*p, w, a_s, b_s) for p in pos[w]])),
                        spec_strict_all=float(np.mean([not rule(*p, w, a_s, b_s) for p in neg])),
                        argmin_within_1h=float(np.mean([abs(x - w) <= 1 for x in ident])),
                        argmin_median=float(np.median(ident)))
        # cross-window: series of window w flagged by the strict rule of another window v
    for w in W:
        calib[w]["flagged_by_other_windows"] = {
            v: float(np.mean([rule(*p, v, calib[v]["strict"]["a"], calib[v]["strict"]["b"]) for p in pos[w]]))
            for v in W if v != w}
    rows = []
    for tag, cache, t in (("main", main_cache, tm), ("census", census_cache, tc)):
        keys = set(zip(t.location_id, t.sensors_id, t.parameter))
        meta = t.set_index(["location_id", "sensors_id", "parameter"])
        for k, s in series_from_cache(cache, keys):
            p = profile(s)
            if p is None:
                continue
            m = meta.loc[k]
            m = m.iloc[0] if isinstance(m, pd.DataFrame) else m
            row = dict(source=tag, location_id=k[0], sensors_id=k[1], parameter=k[2], cc=m.cc,
                       month=m.month, multipollutant=bool(m.multipollutant), rm24_strict=bool(m.rm_strict),
                       acf1=p[1], argmin_k=K[int(np.argmin(p[0]))], r_min=float(np.min(p[0])))
            for w in W:
                row[f"r_{w}"] = float(p[0][K.index(w)])
                row[f"flag_{w}"] = rule(*p, w, calib[w]["strict"]["a"], calib[w]["strict"]["b"])
            rows.append(row)
    v = pd.DataFrame(rows)
    v.to_csv(out.replace(".json", "_series.csv"), index=False)
    res = {"n_reference": n, "windows": W, "calibration": {str(w): calib[w] for w in W}, "application": {}}
    for tag in ("main", "census"):
        x = v[v.source == tag]
        app = {"n_series": int(len(x))}
        for w in W:
            f = x[f"flag_{w}"]
            app[str(w)] = dict(flagged=int(f.sum()), share=float(f.mean()),
                               flagged_not_rm24=int((f & ~x.rm24_strict).sum()),
                               by_country={c: int(n_) for c, n_ in x[f].cc.value_counts().head(10).items()})
        res["application"][tag] = app
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps({k: v_ for k, v_ in res.items() if k != "calibration"}, indent=1))
    for w in W:
        c = calib[w]
        print(w, "strict", c["strict"], "sens/spec held-out", round(c["sens_mean"], 3), round(c["spec_mean"], 3),
              "all", round(c["sens_strict_all"], 3), round(c["spec_strict_all"], 3), "argmin±1", round(c["argmin_within_1h"], 3),
              "other", {k_: round(v_, 3) for k_, v_ in c["flagged_by_other_windows"].items()})


if __name__ == "__main__":
    main(*sys.argv[1:6])
