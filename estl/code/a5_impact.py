"""A-3: does the averaging interval change a model evaluation?  Observed PM series against the CAMS
global forecast (Open-Meteo air-quality API, domain cams_global, hourly, no key), for the month of
each series. r_inst: corr(obs, CAMS hourly); r_trail: corr(obs, CAMS 24-h trailing mean).
Run on every series flagged by the strict rule and on a seeded random set of multi-pollutant series not flagged by the lenient rule, and on the
synthetic running means of the unflagged reference series. Writes results/a5_impact.json and
results/a5_impact_series.csv.  Usage: python a5_impact.py <data csv.gz> <series csv> <out json> N_unflagged
"""
import json, sys, time, urllib.request
import numpy as np, pandas as pd

API = ("https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lat:.4f}&longitude={lon:.4f}"
       "&hourly=pm10,pm2_5&start_date={a}&end_date={b}&timezone=GMT&domains=cams_global")


def cams(lat, lon, a, b):
    for k in range(4):
        try:
            with urllib.request.urlopen(API.format(lat=lat, lon=lon, a=a, b=b), timeout=60) as r:
                j = json.loads(r.read())
            h = j["hourly"]
            return pd.DataFrame({"pm10": h["pm10"], "pm25": h["pm2_5"]},
                                index=pd.to_datetime(h["time"]).tz_localize("UTC")).astype(float)
        except Exception:
            time.sleep(3 * (k + 1))
    return None


def corr(a, b):
    ok = a.notna() & b.notna()
    return float(np.corrcoef(a[ok], b[ok])[0, 1]) if ok.sum() > 200 else np.nan


def main():
    t = pd.read_csv(sys.argv[2]); n_un = int(sys.argv[4])
    t = t[t.month >= "2022-08"]
    flagged = t[t.rm_strict] if "rm_strict" in t else t[t.rm]
    un = t[t.multipollutant & ~t.rm_lenient].sample(n_un, random_state=1) if "rm_lenient" in t else \
        t[t.multipollutant & ~t.rm].sample(min(n_un, int((~t.rm & t.multipollutant).sum())), random_state=1)
    need = set(flagged.location_id) | set(un.location_id)
    import os
    if os.path.isdir(sys.argv[1]):
        d = pd.concat([pd.read_pickle(os.path.join(sys.argv[1], f"{l}.pkl"))[2] for l in need])
    else:
        d = pd.read_csv(sys.argv[1]); d = d[d.location_id.isin(need)]
    d["t"] = pd.to_datetime(d.datetime, utc=True, errors="coerce")
    rows = []
    for kind, sub in (("flagged", flagged), ("unflagged", un)):
        for _, r in sub.iterrows():
            g = d[(d.location_id == r.location_id) & (d.sensors_id == r.sensors_id) & (d.parameter == r.parameter)]
            s = g.set_index("t").value.sort_index(); s = s[~s.index.duplicated()].resample("1h").mean()
            a, b = s.dropna().index.min() - pd.Timedelta("1D"), s.dropna().index.max()
            c = cams(r.lat, r.lon, a.strftime("%Y-%m-%d"), b.strftime("%Y-%m-%d"))
            if c is None:
                continue
            m = c[r.parameter].reindex(s.index)
            mt = c[r.parameter].rolling(24, min_periods=18).mean().reindex(s.index)
            row = dict(kind=kind, location_id=int(r.location_id), cc=r.cc, parameter=r.parameter,
                       r_inst=corr(s, m), r_trail=corr(s, mt))
            if kind == "unflagged":
                sy = s.rolling(24, min_periods=18).mean()
                row.update(r_inst_syn=corr(sy, m), r_trail_syn=corr(sy, mt))
            rows.append(row)
            time.sleep(0.15)
    R = pd.DataFrame(rows); R.to_csv(sys.argv[3].replace(".json", "_series.csv"), index=False)
    out = {}
    for kind in ("flagged", "unflagged"):
        x = R[R.kind == kind].dropna(subset=["r_inst", "r_trail"])
        dlt = (x.r_trail - x.r_inst).to_numpy()
        rng = np.random.default_rng(1); bs = rng.choice(dlt, (10000, len(dlt))).mean(axis=1) if len(dlt) else np.array([np.nan])
        out[kind] = dict(n=int(len(x)), r_inst_median=float(x.r_inst.median()), r_trail_median=float(x.r_trail.median()),
                         delta_mean=float(dlt.mean()) if len(dlt) else None,
                         delta_ci=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                         share_trail_gt_inst=float((dlt > 0).mean()) if len(dlt) else None)
    x = R[R.kind == "unflagged"].dropna(subset=["r_inst", "r_inst_syn", "r_trail_syn"])
    out["synthetic"] = dict(n=int(len(x)), r_inst_orig_median=float(x.r_inst.median()),
                            r_inst_syn_median=float(x.r_inst_syn.median()), r_trail_syn_median=float(x.r_trail_syn.median()),
                            share_understated=float((x.r_inst_syn < x.r_trail_syn).mean()))
    json.dump(out, open(sys.argv[3], "w"), indent=1); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
