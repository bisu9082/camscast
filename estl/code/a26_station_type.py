"""Census shares by station type: multi-pollutant (a gaseous pollutant reported in the same month; proxy for
regulatory monitors) versus PM-only locations; all years and 2026 only.
Usage: python a26_station_type.py <census_series_csv> <out_json> <out_tex>"""
import json, sys
import pandas as pd
c = pd.read_csv(sys.argv[1]); c = c[c.cc.isin(["TR", "TH", "CL", "AU"])]
out, rows = {}, []
name = {"TR": "T\\\"urkiye", "TH": "Thailand", "CL": "Chile", "AU": "Australia"}
for cc in ["TR", "TH", "CL", "AU"]:
    x = c[c.cc == cc]; d = {}
    for lab, sub in (("multi", x[x.multipollutant]), ("pm_only", x[~x.multipollutant])):
        y = sub[sub.month.str[:4] == "2026"]
        d[lab] = dict(flagged=int(sub.rm_strict.sum()), series=int(len(sub)), y2026=f"{int(y.rm_strict.sum())}/{len(y)}")
    out[cc] = d
    f = lambda v: f"{v['flagged']}/{v['series']} ({100*v['flagged']/v['series']:.0f}\\%)" if v["series"] else "--"
    rows.append(f"{name[cc]} & {f(d['multi'])} & {d['multi']['y2026']} & {f(d['pm_only'])} & {d['pm_only']['y2026']} \\\\")
json.dump(out, open(sys.argv[2], "w"), indent=1)
open(sys.argv[3], "w").write("\\begin{tabular}{lrrrr}\n\\toprule\n & \\multicolumn{2}{c}{Multi-pollutant locations} & \\multicolumn{2}{c}{PM-only locations} \\\\\n"
    "Country & All years & 2026 & All years & 2026 \\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
print(json.dumps(out, indent=1))
