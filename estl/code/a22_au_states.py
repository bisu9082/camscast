"""Census of Australia by state or territory (each runs its own monitoring network).
Usage: python a22_au_states.py <census_series_csv> <out_json>"""
import json, sys
import pandas as pd
import reverse_geocoder as rg
t = pd.read_csv(sys.argv[1]); a = t[t.cc == "AU"].copy()
a["state"] = [r["admin1"] for r in rg.search(list(zip(a.lat, a.lon)), mode=1)]
a["year"] = a.month.str[:4]
g = a.groupby("state").agg(series=("rm_strict", "size"), locations=("location_id", "nunique"),
                           strict=("rm_strict", "sum"), lenient=("rm_lenient", "sum"))
g["strict_share"] = g.strict / g.series
y = a[a.year == "2026"].groupby("state").rm_strict.agg(["sum", "size"])
out = {s: dict(series=int(r.series), locations=int(r.locations), strict=int(r.strict), lenient=int(r.lenient),
               strict_share=round(float(r.strict_share), 3),
               y2026=f"{int(y.loc[s, 'sum'])}/{int(y.loc[s, 'size'])}" if s in y.index else "0/0") for s, r in g.iterrows()}
json.dump(out, open(sys.argv[2], "w"), indent=1); print(g.sort_values("strict", ascending=False).to_string()); print(y)
