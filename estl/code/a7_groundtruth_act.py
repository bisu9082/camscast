"""A-4 ground truth: ACT Government open data (Socrata 94a5-zqnn) publishes, for each station and hour,
both the 1-h PM concentration (pm2_5_1_hr, pm10_1_hr) and the AQI-basis value (pm2_5, pm10). Compare
the OpenAQ archive series of the same station with both. Usage: python a7_groundtruth_act.py
"""
import gzip, io, json, os, re, sys, urllib.parse, urllib.request
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "data", "groundtruth")
RES = os.path.join(HERE, "..", "results")
BASE = "https://openaq-data-archive.s3.amazonaws.com/"
STATIONS = {"Civic": 9466}            # OpenAQ location id of the ACT station (from the pilot sample)
MONTH = ("2026-09-01", "2026-10-01")

def get(u):
    with urllib.request.urlopen(u, timeout=120) as r:
        return r.read()

def act(name):
    q = {"$where": f"name='{name}' AND datetime >= '{MONTH[0]}T00:00:00' AND datetime < '{MONTH[1]}T00:00:00'",
         "$limit": "5000", "$order": "datetime"}
    j = json.loads(get("https://www.data.act.gov.au/resource/94a5-zqnn.json?" + urllib.parse.urlencode(q)))
    d = pd.DataFrame(j)
    d["t"] = pd.to_datetime(d.datetime).dt.tz_localize("Australia/Sydney", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC")
    for c in ("pm2_5_1_hr", "pm2_5", "pm10_1_hr", "pm10"):
        d[c] = pd.to_numeric(d.get(c), errors="coerce")
    d = d.set_index("t")[["pm2_5_1_hr", "pm2_5", "pm10_1_hr", "pm10"]]
    return d[d.index.notna() & ~d.index.duplicated()].sort_index()

def openaq(loc):
    x = get(BASE + "?" + urllib.parse.urlencode({"list-type": "2", "prefix": f"records/csv.gz/locationid={loc}/year=2026/month=09/"})).decode()
    parts = [pd.read_csv(io.BytesIO(gzip.decompress(get(BASE + k)))) for k in re.findall(r"<Key>([^<]+)</Key>", x)]
    d = pd.concat(parts); d["t"] = pd.to_datetime(d.datetime, utc=True)
    return d

res = {}
for name, loc in STATIONS.items():
    a = act(name); o = openaq(loc)
    a.to_csv(os.path.join(DATA, f"act_{name}_202609.csv")); o.to_csv(os.path.join(DATA, f"openaq_{loc}_202609.csv"), index=False)
    for par, c1, c24 in (("pm25", "pm2_5_1_hr", "pm2_5"), ("pm10", "pm10_1_hr", "pm10")):
        s = o[o.parameter == par].set_index("t").value.sort_index()
        s = s[~s.index.duplicated()]
        j = pd.concat([s.rename("openaq"), a[c1].rename("act_1h"), a[c24].rename("act_aqi_basis")], axis=1).dropna()
        own24 = a[c1].rolling(24, min_periods=18).mean().reindex(j.index)
        res[f"{name}_{par}"] = dict(
            n_hours=int(len(j)),
            mad_vs_1h=float((j.openaq - j.act_1h).abs().median()),
            mad_vs_aqi_basis=float((j.openaq - j.act_aqi_basis).abs().median()),
            share_equal_aqi_basis_0p05=float(((j.openaq - j.act_aqi_basis).abs() <= 0.05).mean()),
            r_vs_1h=float(j.openaq.corr(j.act_1h)), r_vs_aqi_basis=float(j.openaq.corr(j.act_aqi_basis)),
            r_aqi_basis_vs_own_24h_mean_of_1h=float(j.act_aqi_basis.corr(own24)),
            mad_aqi_basis_vs_own_24h_mean=float((j.act_aqi_basis - own24).abs().median()))
json.dump(res, open(os.path.join(RES, "a7_groundtruth_act.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
