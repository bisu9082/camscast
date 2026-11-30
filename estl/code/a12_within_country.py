"""Confound check for A-3: within the four census countries, compare flagged (strict) and unflagged
(not lenient) series with the CAMS global forecast, so that region does not differ between groups.
Up to N series per group and country (seeded). Writes results/a12_within_country.json"""
import json, os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a5_impact import cams, corr
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "results"); C = os.path.join(H, "..", "data", "cache_census")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 60
t = pd.read_csv(os.path.join(R, "a8_census_TH_TR_CL_AU_AE_series.csv")); t = t[t.month >= "2022-08"]
rows = []
for cc in ("TH", "TR", "CL", "AU"):
    s = t[t.cc == cc]
    for kind, sub in (("flagged", s[s.rm_strict]), ("unflagged", s[~s.rm_lenient])):
        sub = sub.sample(min(N, len(sub)), random_state=1)
        for _, r in sub.iterrows():
            d = pd.read_pickle(os.path.join(C, f"{int(r.location_id)}.pkl"))[2]
            d = d[(d.sensors_id == r.sensors_id) & (d.parameter == r.parameter)].copy()
            d["t"] = pd.to_datetime(d.datetime, utc=True, errors="coerce")
            x = d.set_index("t").value.sort_index(); x = x[~x.index.duplicated()].resample("1h").mean()
            a, b = x.dropna().index.min() - pd.Timedelta("1D"), x.dropna().index.max()
            c = cams(r.lat, r.lon, a.strftime("%Y-%m-%d"), b.strftime("%Y-%m-%d"))
            if c is None:
                continue
            m = c[r.parameter].reindex(x.index); mt = c[r.parameter].rolling(24, min_periods=18).mean().reindex(x.index)
            rows.append(dict(cc=cc, kind=kind, r_inst=corr(x, m), r_trail=corr(x, mt)))
            time.sleep(0.15)
D = pd.DataFrame(rows).dropna(); D["delta"] = D.r_trail - D.r_inst
D.to_csv(os.path.join(R, "a12_within_country_series.csv"), index=False)
out = {}
for cc, g in D.groupby("cc"):
    out[cc] = {k: dict(n=int(len(v)), delta_mean=float(v.delta.mean()), r_inst_median=float(v.r_inst.median()),
                       r_trail_median=float(v.r_trail.median())) for k, v in g.groupby("kind")}
f, u = D[D.kind == "flagged"].delta, D[D.kind == "unflagged"].delta
from scipy import stats
sp = np.sqrt(((len(f) - 1) * f.var() + (len(u) - 1) * u.var()) / (len(f) + len(u) - 2))
out["pooled"] = dict(n_flagged=int(len(f)), n_unflagged=int(len(u)), delta_flagged=float(f.mean()), delta_unflagged=float(u.mean()),
                     cohens_d=float((f.mean() - u.mean()) / sp), mannwhitney_p=float(stats.mannwhitneyu(f, u).pvalue))
json.dump(out, open(os.path.join(R, "a12_within_country.json"), "w"), indent=1); print(json.dumps(out, indent=1))
