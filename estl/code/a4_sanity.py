"""Sanity checks of the running-mean detector on the pilot reference set and the positive control.

1 Monotonicity: share flagged after k-hour trailing means, k = 1, 3, 6, 12, 18, 24, 48.
2 Baseline: series with time order shuffled (seeds 1..10) should never be flagged.
3 Cross-condition: sensitivity/specificity separately for US vs Europe and PM2.5 vs PM10.
4 Positive control: the 19 Abu Dhabi monitors (archive known to hold 24-h running means), by month.
Rule bounds from a3_validation: strict (r24_inc <= -0.04, acf1 >= 0.99), lenient (<= 0.00, >= 0.96).
"""
import json, sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from a2_detect import features, EU
RULES = {"strict": (-0.04, 0.99), "lenient": (0.0, 0.96)}
fl = lambda f, r: f is not None and f["r24_inc"] <= RULES[r][0] and f["acf1"] >= RULES[r][1]
d = pd.read_csv(sys.argv[1]); d["t"] = pd.to_datetime(d.datetime, utc=True, errors="coerce")
t = pd.read_csv(sys.argv[2]); ref = t[t.multipollutant & (t.cc.isin(EU) | (t.cc == "US"))]
S = []
for _, r in ref.iterrows():
    g = d[(d.location_id == r.location_id) & (d.sensors_id == r.sensors_id) & (d.parameter == r.parameter)]
    s = g.set_index("t").value.sort_index(); s = s[~s.index.duplicated()].resample("1h").mean()
    S.append((s, "US" if r.cc == "US" else "EU", r.parameter))
res = {"n_ref": len(S)}
res["monotonicity"] = {}
for k in (1, 3, 6, 12, 18, 24, 48):
    v = [fl(features(s.rolling(k, min_periods=max(1, int(0.75 * k))).mean()), r) for s, _, _ in S for r in ("lenient",)]
    res["monotonicity"][k] = float(np.mean(v))
res["shuffled_flag_rate"] = {}
for r in RULES:
    v = []
    for seed in range(1, 11):
        rng = np.random.default_rng(seed)
        for s, _, _ in S:
            x = s.dropna().to_numpy().copy(); rng.shuffle(x)
            v.append(fl(features(pd.Series(x)), r))
    res["shuffled_flag_rate"][r] = float(np.mean(v))
res["cross_condition"] = {}
for r in RULES:
    for key, sel in (("US", lambda a, b: a == "US"), ("EU", lambda a, b: a == "EU"),
                     ("pm25", lambda a, b: b == "pm25"), ("pm10", lambda a, b: b == "pm10")):
        sub = [s for s, a, b in S if sel(a, b)]
        res["cross_condition"][f"{r}_{key}"] = dict(
            n=len(sub), spec=float(np.mean([not fl(features(s), r) for s in sub])),
            sens=float(np.mean([fl(features(s.rolling(24, min_periods=18).mean()), r) for s in sub])))
# positive control: Abu Dhabi archive, by station-month
a = pd.read_csv(sys.argv[3])
pc = []
tcol = "t" if "t" in a.columns else "datetime"
a["t"] = pd.to_datetime(a[tcol], utc=True, errors="coerce")
par = "parameter" if "parameter" in a.columns else None
a = a[a[par] == "pm10"] if par else a
loc = "location_id" if "location_id" in a.columns else a.columns[0]
for (lid, m), g in a.groupby([loc, a.t.dt.to_period("M")]):
    s = g.set_index("t").value.sort_index(); s = s[~s.index.duplicated()].resample("1h").mean()
    if s.notna().sum() >= 0.6 * 20 * 24:
        f = features(s); pc.append(dict(station=str(lid), month=str(m), strict=fl(f, "strict"), lenient=fl(f, "lenient"),
                                       r24=None if f is None else f["r24_inc"], acf1=None if f is None else f["acf1"]))
pc = pd.DataFrame(pc)
res["positive_control"] = dict(station_months=int(len(pc)), stations=int(pc.station.nunique()),
                               strict=float(pc.strict.mean()), lenient=float(pc.lenient.mean()))
json.dump(res, open(sys.argv[4], "w"), indent=1); print(json.dumps(res, indent=1))
