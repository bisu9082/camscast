"""Distribution of detector features on reference series (US/EU multi-pollutant stations): original
(presumed hourly) versus the same series after a 24-h trailing mean (synthetic running mean)."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from a2_detect import features, EU
d = pd.read_csv(sys.argv[1]); d["t"] = pd.to_datetime(d.datetime, utc=True, errors="coerce")
t = pd.read_csv(sys.argv[2])
ref = t[t.multipollutant & (t.cc.isin(EU) | (t.cc == "US"))]
rows = []
for _, r in ref.iterrows():
    g = d[(d.location_id == r.location_id) & (d.sensors_id == r.sensors_id) & (d.parameter == r.parameter)]
    s = g.set_index("t").value.sort_index(); s = s[~s.index.duplicated()].resample("1h").mean()
    o = features(s); y = features(s.rolling(24, min_periods=18).mean())
    if o and y:
        rows.append(dict(kind="orig", **o)); rows.append(dict(kind="syn", **y))
f = pd.DataFrame(rows)
print(f.groupby("kind")[["r24_inc", "acf1", "rough", "frac_repeat"]].describe(percentiles=[.05, .5, .95]).T.round(3).to_string())
f.to_csv(sys.argv[3], index=False)
