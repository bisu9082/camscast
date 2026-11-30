"""A-1/A-2: running-mean signature of OpenAQ PM series and detector validation.

For each sensor series (one month, hourly UTC grid):
  r24_inc  corr(dx_t, dx_{t-24}) of hourly increments dx. A trailing 24-h mean x of hourly h has
           dx_t = (h_t - h_{t-24})/24, so r24_inc is about -0.5 for uncorrelated h and stays negative
           with a diurnal cycle; hourly concentrations give r24_inc > 0 when a diurnal cycle exists.
  acf1     lag-1 autocorrelation of x
  rough    sd(dx)/sd(x)
Rules: thresholds chosen on held-out split halves of the pilot reference set (a3_validate.py):
  strict r24_inc <= -0.04 and acf1 >= 0.99; lenient r24_inc <= 0.00 and acf1 >= 0.96. A first rule
  (-0.25, 0.95) fixed before the pilot had sensitivity 0.42 and was replaced.
Validation (A-2): on series from multi-pollutant stations in the US and in Europe (presumed hourly
concentrations), specificity = share not flagged; sensitivity = share flagged after a 24-h trailing
mean is applied to the same series. 95% CIs by 10,000 bootstrap resamples of series (seeds 1..10 for
the resampling stream, reported as range). Positive control: the 19 Abu Dhabi monitors (known).
Usage: python a2_detect.py <sample csv.gz | cache dir> <out json>
"""
import json
import sys

import numpy as np
import pandas as pd
import reverse_geocoder as rg

EU = set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE GB NO CH IS".split())
GAS = ("no2", "o3", "so2", "co")


def features(x):
    x = x.astype(float)
    dx = x.diff()
    ok = dx.notna() & dx.shift(24).notna()
    ok1 = x.notna() & x.shift(1).notna()
    if ok.sum() < 200 or x.std() == 0:
        return None
    return dict(n=int(x.notna().sum()),
                r24_inc=float(np.corrcoef(dx[ok], dx.shift(24)[ok])[0, 1]),
                acf1=float(np.corrcoef(x[ok1], x.shift(1)[ok1])[0, 1]),
                rough=float(dx.std() / x.std()),
                frac_repeat=float((dx == 0).mean()))


RULES = {"strict": (-0.04, 0.99), "lenient": (0.0, 0.96)}   # bounds from a3_validate (held-out)


def rm_flag(f, rule="lenient"):
    a, b = RULES[rule]
    return f is not None and f["r24_inc"] <= a and f["acf1"] >= b


def frames(path):
    """A csv.gz of a sample, or a cache directory of per-location pickles (streamed)."""
    import glob, os
    if os.path.isdir(path):
        for f in sorted(glob.glob(os.path.join(path, "*.pkl"))):
            _, _, d = pd.read_pickle(f)
            if d is not None and len(d):
                yield d
    else:
        yield pd.read_csv(path)


def series_table(path):
    rows = []
    for d in frames(path):
        rows += _series_rows(d)
    t = pd.DataFrame(rows)
    cc = rg.search(list(zip(t.lat, t.lon)), mode=1)
    t["cc"] = [c["cc"] for c in cc]
    return t


def _series_rows(d):
    d = d.copy()
    d["t"] = pd.to_datetime(d.datetime, utc=True, errors="coerce")
    d = d.dropna(subset=["t", "value"])
    d = d[(d.value >= 0) & (d.value < 5000)]
    rows = []
    for (loc, sid, par), g in d.groupby(["location_id", "sensors_id", "parameter"]):
        s = g.set_index("t").value.sort_index()
        s = s[~s.index.duplicated()]
        s = s.resample("1h").mean()
        if s.notna().sum() < 20 * 24 * 0.6:
            continue
        f = features(s)
        if f is None:
            continue
        syn = features(s.rolling(24, min_periods=18).mean())
        params = str(g.params_at_location.iloc[0]).split(";")
        rows.append(dict(location_id=int(loc), sensors_id=int(sid), parameter=par,
                         location=str(g.location.iloc[0]), lat=float(g.lat.iloc[0]), lon=float(g.lon.iloc[0]),
                         month=str(s.dropna().index.min())[:7], multipollutant=any(p in params for p in GAS),
                         **f, rm=rm_flag(f), rm_strict=rm_flag(f, "strict"), rm_lenient=rm_flag(f),
                         syn_rm=rm_flag(syn)))
    return rows


def boot_share(v, n=10000, seed=1):
    v = np.asarray(v, float)
    r = np.random.default_rng(seed)
    b = r.choice(v, (n, len(v))).mean(axis=1)
    return [float(v.mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def main():
    t = series_table(sys.argv[1])
    t.to_csv(sys.argv[2].replace(".json", "_series.csv"), index=False)
    ref = t[t.multipollutant & (t.cc.isin(EU) | (t.cc == "US"))]
    res = dict(n_series=int(len(t)), n_locations=int(t.location_id.nunique()),
               n_multipollutant_series=int(t.multipollutant.sum()),
               validation=dict(n_ref_series=int(len(ref)),
                               specificity=[boot_share(~ref.rm, seed=s)[0:3] for s in range(1, 11)],
                               sensitivity=[boot_share(ref.syn_rm, seed=s)[0:3] for s in range(1, 11)]),
               prevalence={f"{r}_{g}": boot_share(sub[f"rm_{r}"]) for r in RULES
                           for g, sub in (("all", t), ("multipollutant", t[t.multipollutant]),
                                          ("pm_only", t[~t.multipollutant]))})
    by = t.groupby("cc").agg(series=("rm", "size"), locations=("location_id", "nunique"),
                             rm_strict=("rm_strict", "sum"), rm=("rm_lenient", "sum"),
                             rm_locations=("location_id", lambda x: int(t.loc[x.index][t.loc[x.index].rm_lenient].location_id.nunique())))
    res["by_country"] = {k: {c: int(v[c]) for c in by.columns} for k, v in by.iterrows()}
    json.dump(res, open(sys.argv[2], "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "by_country"}, indent=1))
    print(by[by.rm > 0].sort_values("rm", ascending=False).head(30).to_string())


if __name__ == "__main__":
    main()
