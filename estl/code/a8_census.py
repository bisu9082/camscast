"""A-4 census: every archive location in selected countries (from the geo index), latest month,
running-mean detector. Countries by reverse geocoding of the coordinates in data/geo_index.csv.
Usage: python a8_census.py CC [CC ...]      e.g. TH TR CL AU AE
Writes results/a8_census_<CCs>.json and _series.csv
"""
import concurrent.futures as cf, json, os, sys
import pandas as pd, reverse_geocoder as rg
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a1_sample_fetch as A1
from a2_detect import _series_rows, boot_share, RULES
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "data"); RES = os.path.join(HERE, "..", "results")

def main():
    ccs = sys.argv[1:]
    g = pd.read_csv(os.path.join(DATA, "geo_index.csv"))
    g = g[(g.status == "ok") & g.lat.notna() & g.lon.notna()].copy()
    g["cc"] = [c["cc"] for c in rg.search(list(zip(g.lat.astype(float), g.lon.astype(float))), mode=1)]
    g.to_csv(os.path.join(DATA, "geo_index_cc.csv"), index=False)
    sel = g[g.cc.isin(ccs)]
    A1.CACHE = os.path.join(DATA, "cache_census"); os.makedirs(A1.CACHE, exist_ok=True)
    rows = []
    with cf.ThreadPoolExecutor(32) as ex:
        for loc, ym, d in ex.map(A1.one, sel.location_id.astype(int).tolist()):
            if d is not None and len(d):
                rows += _series_rows(d)
    t = pd.DataFrame(rows)
    t = t.merge(sel[["location_id", "cc"]], on="location_id", how="left")
    tag = "_".join(ccs)
    t.to_csv(os.path.join(RES, f"a8_census_{tag}_series.csv"), index=False)
    out = {"archive_locations_by_cc": sel.cc.value_counts().to_dict(), "by_cc": {}}
    for cc, s in t.groupby("cc"):
        recent = s[s.month >= "2025-01"]
        out["by_cc"][cc] = dict(series=int(len(s)), locations=int(s.location_id.nunique()),
                                strict=boot_share(s.rm_strict), lenient=boot_share(s.rm_lenient),
                                strict_locations=int(s[s.rm_strict].location_id.nunique()),
                                recent_series=int(len(recent)),
                                recent_strict=boot_share(recent.rm_strict) if len(recent) else None,
                                by_year={y: dict(n=int(len(v)), strict=int(v.rm_strict.sum()))
                                         for y, v in s.groupby(s.month.str[:4])})
    json.dump(out, open(os.path.join(RES, f"a8_census_{tag}.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
