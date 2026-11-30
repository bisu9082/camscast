"""SI tables for manuscript A from results/*.json; flagged-location list as CSV. Writes manuscript/si_*.tex"""
import json, os
import pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "results"); M = os.path.join(H, "..", "manuscript")
J = lambda n: json.load(open(os.path.join(R, n)))
def w(name, lines): open(os.path.join(M, name), "w").write("\n".join(lines) + "\n")
f2 = lambda x: f"{x:.2f}"; f3 = lambda x: f"{x:.3f}"
# S1 first rule (pilot) and split-half validation
p = J("a2_pilot_3000.json"); a3 = J("a3_validation.json")
L = [r"\begin{tabular}{lrrrrr}", r"\toprule", r"Split seed & $a$ (r24\_inc $\le$) & $b$ (acf1 $\ge$) & Sensitivity [95\% CI] & Specificity [95\% CI] & Test pairs \\", r"\midrule"]
for s in a3["seeds"]:
    L.append(f"{s['seed']} & {s['a']:.2f} & {s['b']:.2f} & {f3(s['sensitivity'])} [{f3(s['sens_ci'][0])}, {f3(s['sens_ci'][1])}] & {f3(s['specificity'])} [{f3(s['spec_ci'][0])}, {f3(s['spec_ci'][1])}] & {s['n_test']} \\\\")
L += [r"\bottomrule", r"\end{tabular}"]; w("si_split.tex", L)
first = dict(n=p["validation"]["n_ref_series"], sens=p["validation"]["sensitivity"][0][0], spec=p["validation"]["specificity"][0][0])
# S2 sanity
s4 = J("a4_sanity.json")
L = [r"\begin{tabular}{lr}", r"\toprule", r"Trailing-mean window applied to reference series & Share flagged (lenient) \\", r"\midrule"]
for k, v in s4["monotonicity"].items(): L.append(f"{k} h & {f3(v)} \\\\")
L += [r"\midrule", r"Time order shuffled (10 seeds), strict / lenient & " + f"{f3(s4['shuffled_flag_rate']['strict'])} / {f3(s4['shuffled_flag_rate']['lenient'])}" + r" \\", r"\midrule",
      r"Cross-condition (rule, subset) & Sensitivity / specificity (n) \\", r"\midrule"]
for k, v in s4["cross_condition"].items(): L.append(f"{k.replace('_', ', ')} & {f3(v['sens'])} / {f3(v['spec'])} ({v['n']}) \\\\")
pc = s4["positive_control"]
L += [r"\midrule", f"Positive control: Abu Dhabi, {pc['stations']} stations, {pc['station_months']} station-months, strict / lenient & {f3(pc['strict'])} / {f3(pc['lenient'])} \\\\", r"\bottomrule", r"\end{tabular}"]
w("si_sanity.tex", L)
# S3 prevalence main sample
a2 = J("a2_main_15000.json"); c9 = J("a9_cluster_ci.json")
L = [r"\begin{tabular}{lrrr}", r"\toprule", r"Rule & All series & Multi-pollutant stations & PM-only locations \\", r"\midrule"]
for r in ("strict", "lenient"):
    L.append(f"{r} & " + " & ".join(f"{100*a2['prevalence'][f'{r}_{g}'][0]:.1f} [{100*a2['prevalence'][f'{r}_{g}'][1]:.1f}, {100*a2['prevalence'][f'{r}_{g}'][2]:.1f}]" for g in ("all", "multipollutant", "pm_only")) + r" \\")
L += [r"\midrule", r"\multicolumn{4}{l}{Location-cluster bootstrap, all series: strict " + f"{100*c9['main']['rm_strict']['share']:.1f}\\% [{100*min(c9['main']['rm_strict']['ci_lo']):.1f}, {100*max(c9['main']['rm_strict']['ci_hi']):.1f}]; lenient {100*c9['main']['rm_lenient']['share']:.1f}\\% [{100*min(c9['main']['rm_lenient']['ci_lo']):.1f}, {100*max(c9['main']['rm_lenient']['ci_hi']):.1f}]" + r"} \\",
      r"\bottomrule", r"\end{tabular}"]
w("si_prevalence.tex", L)
# S4 census by country and year
cen = J("a8_census_TH_TR_CL_AU_AE.json")
names = {"TR": "T\\\"urkiye", "TH": "Thailand", "CL": "Chile", "AU": "Australia", "AE": "United Arab Emirates$^a$"}
L = [r"\begin{tabular}{lrrrrp{5.6cm}}", r"\toprule", r"Country & Archive locations & Series (locations) & Strict, \% [95\% CI] & Lenient, \% & Strict by year (flagged/series) \\", r"\midrule"]
for cc in ("TR", "TH", "CL", "AU", "AE"):
    v = cen["by_cc"][cc]; c = c9["census"][cc]["rm_strict"]
    yrs = "; ".join(f"{y}: {d['strict']}/{d['n']}" for y, d in sorted(v["by_year"].items()))
    L.append(f"{names[cc]} & {cen['archive_locations_by_cc'][cc]} & {v['series']} ({v['locations']}) & {100*c['share']:.1f} [{100*c['ci'][0]:.1f}, {100*c['ci'][1]:.1f}] & {100*c9['census'][cc]['rm_lenient']['share']:.1f} & \\footnotesize {yrs} \\\\")
L += [r"\bottomrule", r"\end{tabular}"]; w("si_census.tex", L)
# S5 ACT ground truth
gt = J("a7_groundtruth_act.json")
L = [r"\begin{tabular}{lrrrrrr}", r"\toprule", r"Civic, Sept 2026 & Hours & r (archive, 1-h) & MAD (archive, 1-h) & r (archive, index basis) & MAD (archive, index basis) & Share within 0.05 \\", r"\midrule"]
for k, v in gt.items():
    L.append(f"{k.split('_')[1].upper().replace('PM25','PM$_{2.5}$').replace('PM10','PM$_{10}$')} & {v['n_hours']} & {f2(v['r_vs_1h'])} & {f2(v['mad_vs_1h'])} & {v['r_vs_aqi_basis']:.5f} & {f2(v['mad_vs_aqi_basis'])} & {f3(v['share_equal_aqi_basis_0p05'])} \\\\")
L += [r"\bottomrule", r"\end{tabular}"]; w("si_act.tex", L)
# S6 impact
a5 = J("a5_main.json"); W = J("a12_within_country.json"); ef = J("a5_effect_sizes.json")
L = [r"\begin{tabular}{llrrrr}", r"\toprule", r"Set & Group & n & r same hour (median) & r 24-h mean (median) & Mean difference \\", r"\midrule"]
for g in ("flagged", "unflagged"):
    v = a5[g]; L.append(f"Random sample & {g} & {v['n']} & {f2(v['r_inst_median'])} & {f2(v['r_trail_median'])} & {f3(v['delta_mean'])} [{f3(v['delta_ci'][0])}, {f3(v['delta_ci'][1])}] \\\\")
for cc in ("TH", "CL", "TR", "AU"):
    for g in ("flagged", "unflagged"):
        v = W[cc][g]; L.append(f"{names[cc].replace('$^a$','')} & {g} & {v['n']} & {f2(v['r_inst_median'])} & {f2(v['r_trail_median'])} & {f3(v['delta_mean'])} \\\\")
sy = a5["synthetic"]
L += [r"\midrule", f"Synthetic & unflagged series after 24-h trailing mean & {sy['n']} & {f2(sy['r_inst_syn_median'])} & {f2(sy['r_trail_syn_median'])} & share understated {f3(sy['share_understated'])} \\\\",
      r"\bottomrule", r"\end{tabular}"]
w("si_impact.tex", L)
# flagged locations CSV
main = pd.read_csv(os.path.join(R, "a2_main_15000_series.csv")); c8 = pd.read_csv(os.path.join(R, "a8_census_TH_TR_CL_AU_AE_series.csv"))
fl = pd.concat([main[main.rm_strict].assign(source="random sample"), c8[c8.rm_strict].assign(source="census")])
fl = fl[["source", "cc", "location_id", "location", "lat", "lon", "parameter", "month", "r24_inc", "acf1"]].drop_duplicates(["location_id", "parameter", "month"])
fl.to_csv(os.path.join(M, "SI_flagged_series.csv"), index=False)
json.dump(dict(first_rule=first, n_flagged_rows=int(len(fl)), n_flagged_locations=int(fl.location_id.nunique()),
               effect=ef, within=W["pooled"]), open(os.path.join(M, "si_numbers.json"), "w"), indent=1)
print("SI tables written; flagged rows", len(fl), "locations", fl.location_id.nunique(), "first rule", first)
