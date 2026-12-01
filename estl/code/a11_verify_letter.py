"""Rebuild every number quoted in manuscript/letter.tex from results/*.json and check it occurs."""
import json, os, re, sys
import pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "results")
J = lambda n: json.load(open(os.path.join(R, n)))
tex = re.sub(r"\s+", " ", open(os.path.join(H, "..", "manuscript", "letter.tex")).read())
a2, a3, a4, a5, a7, a9, ef = J("a2_main_15000.json"), J("a3_validation.json")["summary"], J("a4_sanity.json"), J("a5_main.json"), J("a7_groundtruth_act.json"), J("a9_cluster_ci.json"), J("a5_effect_sizes.json")
cen = J("a8_census_TH_TR_CL_AU_AE.json")["by_cc"]; ci = a9["census"]
p = lambda x: f"{100*x:.0f}"
V, C, X = J("a17_validation_by_rule.json"), J("a18_corrected_prevalence.json"), J("a19_exposure_relevance.json")
v = a2["validation"]; spec, sens = v["specificity"][0], v["sensitivity"][0]
m = a9["main"]
chk = [
 f"{a2['n_series']:,} PM series at {a2['n_locations']:,} locations in 115 countries",
 f"a sensitivity of {sens[0]:.2f} ({sens[1]:.2f}--{sens[2]:.2f}) and a specificity of {spec[0]:.2f} ({spec[1]:.2f}--{spec[2]:.2f})",
 f"sensitivity of {V['strict']['sensitivity'][0]:.2f} ({V['strict']['sensitivity'][1]:.2f}--{V['strict']['sensitivity'][2]:.2f}) and a specificity of {V['strict']['specificity'][0]:.3f} ({V['strict']['specificity'][1]:.3f}--{V['strict']['specificity'][2]:.3f})",
 f"(sensitivity {V['strict']['sensitivity'][0]:.2f}, specificity {V['strict']['specificity'][0]:.3f})",
 f"the two rules agree: {100*C['strict']['corrected']:.1f}\\% ({100*C['strict']['corrected_ci'][0]:.1f}--{100*C['strict']['corrected_ci'][1]:.1f}) and {100*C['lenient']['corrected']:.1f}\\% ({100*C['lenient']['corrected_ci'][0]:.1f}--{100*C['lenient']['corrected_ci'][1]:.1f})",
 f"monthly maximum to a median {X['reference']['max_ratio'][0]:.2f} ({X['reference']['max_ratio'][1]:.2f}--{X['reference']['max_ratio'][2]:.2f})",
 f"99th percentile to {X['reference']['p99_ratio'][0]:.2f} ({X['reference']['p99_ratio'][1]:.2f}--{X['reference']['p99_ratio'][2]:.2f})",
 f"lag of {X['reference']['lag_h'][0]:.0f}~h (9--14~h for {p(X['reference']['share_lag_9_to_14'])}\\% of series)",
 f"Applied to the {X['reference']['lag_h'][3]:,} usable reference",
 f"(median ratio {X['reference']['max_ratio'][0]:.2f}) and lags the hourly signal by {X['reference']['lag_h'][0]:.0f} h",
 f"was {X['act_civic']['pm25']['max_archive']:.1f}~\\ugm{{}}, against {X['act_civic']['pm25']['max_1h']:.1f}~\\ugm{{}}",
 f"mean sensitivity of {a3['sens_mean']:.2f} (range {a3['sens_range'][0]:.2f}--{a3['sens_range'][1]:.2f}",
 f"specificity of {a3['spec_mean']:.2f} ({a3['spec_range'][0]:.2f}--{a3['spec_range'][1]:.2f})",
 f"from {a4['monotonicity']['1']:.3f} for 1-h to {a4['monotonicity']['24']:.2f} for 24-h trailing means but was {a4['monotonicity']['48']:.2f} for 48-h",
 f"Of {a4['positive_control']['station_months']} station-months", f"{p(a4['positive_control']['strict'])}\\% were flagged",
 f"{100*m['rm_strict']['share']:.1f}\\% ({100*min(m['rm_strict']['ci_lo']):.1f}--{100*max(m['rm_strict']['ci_hi']):.1f})",
 f"{100*m['rm_lenient']['share']:.1f}\\% ({100*min(m['rm_lenient']['ci_lo']):.1f}--{100*max(m['rm_lenient']['ci_hi']):.1f})",
]
for cc, name in (("TR", "T\\\"urkiye"), ("TH", "Thailand"), ("CL", "Chile"), ("AU", "Australia")):
    s = ci[cc]["rm_strict"]
    chk.append(f"{p(s['share'])}\\% ({p(s['ci'][0])}--{p(s['ci'][1])}) of {s['series']}")
chk += [f"lenient rule flags {p(ci['CL']['rm_lenient']['share'])}\\%",
        f"the {cen['TR']['recent_series']} more recent series",
        f"(r = {a7['Civic_pm25']['r_vs_aqi_basis']:.5f}; {p(a7['Civic_pm25']['share_equal_aqi_basis_0p05'])}\\% of {a7['Civic_pm25']['n_hours']} hours",
        f"1-h concentration (r = {a7['Civic_pm25']['r_vs_1h']:.2f}",
        f"(r = {a7['Civic_pm25']['r_aqi_basis_vs_own_24h_mean_of_1h']:.2f})",
        f"For the {a5['flagged']['n']} flagged series", f"was {a5['flagged']['r_inst_median']:.2f} when compared hour by hour and {a5['flagged']['r_trail_median']:.2f}",
        f"(difference +{a5['flagged']['delta_mean']:.2f}, {a5['flagged']['delta_ci'][0]:.2f}--{a5['flagged']['delta_ci'][1]:.2f}",
        f"For {a5['unflagged']['n']} unflagged series the difference was ${a5['unflagged']['delta_mean']:.2f}$ (${a5['unflagged']['delta_ci'][0]:.2f}$ to ${a5['unflagged']['delta_ci'][1]:.2f}$)",
        f"Cohen's $d$ = {ef['cohens_d_flagged_vs_unflagged']:.2f}", f"in {p(a5['synthetic']['share_understated'])}\\% of them",
        f"median r {a5['flagged']['r_inst_median']:.2f} instead of {a5['flagged']['r_trail_median']:.2f}"]
S = pd.read_csv(os.path.join(R, "a8_census_TH_TR_CL_AU_AE_series.csv")); S = S[S.month.str[:4] == "2026"].groupby("cc").rm_strict.mean()
chk.append(f"{p(S['TH'])}\\% were flagged in Thailand, {p(S['CL'])}\\% in Chile and {p(S['AU'])}\\%")
WS, AU = J("a23_window_summary.json"), J("a22_au_states.json")
chk += [f"rules for 8- and 12-h\nwindows flagged {100*WS['8']['observed_share']:.1f}\\% and {100*WS['12']['observed_share']:.1f}\\%".replace("\n", " "),
        f"{WS['48']['overlap_with_24h_strict']} of the {WS['48']['flagged']} series flagged as 48-h means",
        f"Queensland ({AU['Queensland']['strict']} of {AU['Queensland']['series']} series)",
        f"Australian Capital Territory ({AU['Australian Capital Territory']['strict']} of {AU['Australian Capital Territory']['series']})",
        f"(0 of {sum(v['series'] for k, v in AU.items() if v['strict'] == 0)})"]
assert sum(v["strict"] for v in AU.values()) == round(ci["AU"]["rm_strict"]["share"] * ci["AU"]["rm_strict"]["series"])
CA = J("a21_window_scan.json")["calibration"]; se = [CA[w]["sens_mean"] for w in ("8", "12", "24", "48")]; sp = [CA[w]["spec_mean"] for w in ("8", "12", "24", "48")]
chk += [f"(held-out sensitivity {min(se):.2f}--{max(se):.2f}, specificity\n{min(sp):.2f}--{max(sp):.2f})".replace("\n", " "),
        f"(specificity {CA['3']['spec_mean']:.2f} and {CA['6']['spec_mean']:.2f})"]
ST = J("a26_station_type.json"); pp = lambda d: p(d["flagged"] / d["series"])
chk += [f"{pp(ST['TR']['multi'])}\\% in T\\\"urkiye and {pp(ST['TH']['multi'])}\\% in Thailand",
        f"where all came from the two jurisdictions"]
assert sum(v["strict"] for k, v in AU.items() if k in ("Queensland", "Australian Capital Territory")) == sum(v["strict"] for v in AU.values())
# cover letter: every number it quotes must match the results
CL = os.path.join(H, "..", "manuscript", "cover_letter.tex")
cov = re.sub(r"\s+", " ", open(CL).read()) if os.path.exists(CL) else None
cchk = [f"sensitivity {V['strict']['sensitivity'][0]:.2f}, specificity {V['strict']['specificity'][0]:.3f}",
        f"{100*m['rm_strict']['share']:.1f}\\% of PM series sampled from 115",
        f"the share is {p(ci['AU']['rm_strict']['share'])}--{p(ci['TR']['rm_strict']['share'])}\\%",
        f"(r = {a7['Civic_pm25']['r_vs_aqi_basis']:.5f})", f"lag the hourly signal by {X['reference']['lag_h'][0]:.0f}~h",
        f"{p(S['TH'])}\\% in Thailand, {p(S['CL'])}\\% in Chile and {p(S['AU'])}\\% in Australia",
        "OpenAQ; particulate matter; data quality; averaging interval; air quality index; model evaluation",
        "release v2.1.3"]
kw = re.search(r"\\keywords\{([^}]*)\}", tex).group(1)
assert cov is None or kw.replace(", ", "; ") in cov, "keywords differ between letter and cover letter"
bad_c = [c for c in cchk if c not in cov] if cov else []
for c in bad_c: print("MISSING (cover letter):", c)
assert not bad_c
W = J("a12_within_country.json")
f2 = lambda x: (f"$+$" if x >= 0 else "$-$") + f"{abs(x):.3f}"
for cc in ("TH", "CL", "TR", "AU"):
    chk.append(f"{f2(W[cc]['flagged']['delta_mean'])}")
    chk.append(f"{f2(W[cc]['unflagged']['delta_mean'])}")
chk.append(f"(pooled $d$ = {W['pooled']['cohens_d']:.2f}, $p < 10^{{-15}}$)")
assert W["pooled"]["mannwhitney_p"] < 1e-15
assert ef["mannwhitney_p"] < 1e-20
bad = [c for c in chk if c not in tex]
for c in bad: print("MISSING:", c)
print(len(chk), "phrases,", len(bad), "missing"); sys.exit(1 if bad else 0)
