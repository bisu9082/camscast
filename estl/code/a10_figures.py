"""Figures for manuscript A (ES&T Letters): Fig1 (map + country shares), Fig2 (ACT ground truth +
model-correlation shift), TOC graphic. Reads results/ and data/; writes figures/*.png|pdf"""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..", "results"); D = os.path.join(HERE, "..", "data")
F = os.path.join(HERE, "..", "figures")
INK, INK2, MUTED, GRID = "#1a1a1a", "#4d4d4d", "#9a9a9a", "#e3e3e3"
RED, BLUE, ORANGE = "#c8423b", "#2a6fb0", "#e08a2c"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "axes.edgecolor": "#b8b8b8", "axes.linewidth": 0.6,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "pdf.fonttype": 42,
                     "legend.frameon": False})

def save(fig, name):
    fig.savefig(os.path.join(F, name + ".png"), dpi=600); fig.savefig(os.path.join(F, name + ".pdf")); plt.close(fig)

# ---------- Figure 1
g = pd.read_csv(os.path.join(D, "geo_index_cc.csv"))
g = g[(g.lat - g.lon).abs() >= 0.001]          # lat copied into lon in the source record: not plotted
cen = pd.read_csv(os.path.join(R, "a8_census_TH_TR_CL_AU_AE_series.csv"))
main = pd.read_csv(os.path.join(R, "a2_main_15000_series.csv"))
ci = json.load(open(os.path.join(R, "a9_cluster_ci.json")))
flag_loc = set(cen[cen.rm_strict].location_id) | set(main[main.rm_strict].location_id)
fig = plt.figure(figsize=(7.0, 2.9))
ax = fig.add_axes([0.0, 0.04, 0.64, 0.92])
ax.scatter(g.lon, g.lat, s=0.15, c=MUTED, lw=0, rasterized=True)
fl = g[g.location_id.isin(flag_loc)]
ax.scatter(fl.lon, fl.lat, s=9, c=RED, lw=0.25, edgecolors="white", zorder=3, rasterized=True)
ax.set_xlim(-180, 180); ax.set_ylim(-58, 80); ax.set_aspect(1.15); ax.axis("off")
ax.text(0.0, 1.0, "a", transform=ax.transAxes, fontsize=9, fontweight="bold", va="top")
ax.text(0.02, 0.02, f"grey: {len(g):,} archive locations   red: {len(fl):,} locations with a 24-h running-mean PM series",
        transform=ax.transAxes, fontsize=6, color=INK2)
bx = fig.add_axes([0.725, 0.17, 0.20, 0.73])
rows = [("Türkiye", ci["census"]["TR"]), ("Thailand", ci["census"]["TH"]), ("Chile", ci["census"]["CL"]), ("Australia", ci["census"]["AU"])]
y = np.arange(len(rows) + 1)[::-1]
for yy, (lab, v) in zip(y[:-1], rows):
    s, (lo, hi) = v["rm_strict"]["share"], v["rm_strict"]["ci"]
    bx.barh(yy, 100 * s, color=RED, height=0.62)
    bx.errorbar(100 * s, yy, xerr=[[100 * (s - lo)], [100 * (hi - s)]], color=INK, lw=0.7, capsize=1.5)
    bx.text(100 * hi + 2, yy, f"{100*s:.0f}%\n(n={v['rm_strict']['series']})", va="center", fontsize=6, color=INK2)
m = ci["main"]["rm_strict"]
bx.barh(y[-1], 100 * m["share"], color=MUTED, height=0.62)
bx.text(100 * m["share"] + 2, y[-1], f"{100*m['share']:.1f}%\n(n={len(main):,})", va="center", fontsize=6, color=INK2)
bx.set_yticks(y); bx.set_yticklabels([r[0] for r in rows] + ["random sample,\n115 countries"])
bx.set_xlim(0, 100); bx.set_xlabel("24-h running means (% of PM series)")
for sp in ("top", "right"): bx.spines[sp].set_visible(False)
bx.text(-0.42, 1.04, "b", transform=bx.transAxes, fontsize=9, fontweight="bold", va="top")
save(fig, "Fig1_map_shares")

# ---------- Figure 2
a = pd.read_csv(os.path.join(D, "groundtruth", "act_Civic_202609.csv"), parse_dates=["t"]).set_index("t")
o = pd.read_csv(os.path.join(D, "groundtruth", "openaq_9466_202609.csv")); o["t"] = pd.to_datetime(o.datetime, utc=True)
o = o[o.parameter == "pm25"].set_index("t").value.sort_index(); o = o[~o.index.duplicated()]
w0, w1 = pd.Timestamp("2026-09-08", tz="UTC"), pd.Timestamp("2026-09-15", tz="UTC")
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 2.4), gridspec_kw=dict(width_ratios=[1.45, 1], wspace=0.32, left=0.07, right=0.98, bottom=0.2, top=0.84))
aa = a.loc[w0:w1]; oo = o.loc[w0:w1]
a1.plot(aa.index, aa.pm2_5_1_hr, color=MUTED, lw=0.8, label="agency 1-h concentration")
a1.plot(aa.index, aa.pm2_5, color=BLUE, lw=1.6, label="agency 24-h value (AQI basis)")
a1.plot(oo.index, oo.values, color=ORANGE, lw=0.9, ls=(0, (2, 1.5)), label="OpenAQ archive")
gt = json.load(open(os.path.join(R, "a7_groundtruth_act.json")))["Civic_pm25"]
a1.set_ylabel("PM$_{2.5}$ (µg m$^{-3}$)"); a1.legend(loc="upper left", fontsize=6)
a1.set_title("Canberra (Civic), 8-15 Sep 2026", fontsize=7, loc="left", color=INK)
a1.text(1.0, 1.13, f"archive vs agency 24-h value: r = {gt['r_vs_aqi_basis']:.5f}\narchive vs agency 1-h value: r = {gt['r_vs_1h']:.2f}\n(September, n = {gt['n_hours']} h)",
        transform=a1.transAxes, ha="right", va="top", fontsize=5.6, color=INK2)
a1.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
for sp in ("top", "right"): a1.spines[sp].set_visible(False)
a1.text(-0.1, 1.08, "a", transform=a1.transAxes, fontsize=9, fontweight="bold")
im = pd.read_csv(os.path.join(R, "a5_main_series.csv"))
f_ = im[im.kind == "flagged"].dropna(subset=["r_inst", "r_trail"]); u_ = im[im.kind == "unflagged"].dropna(subset=["r_inst", "r_trail"])
bins = np.arange(-0.4, 0.81, 0.05)
a2.hist(u_.r_trail - u_.r_inst, bins=bins, color=MUTED, alpha=0.8, label=f"other (n={len(u_)})", density=True)
a2.hist(f_.r_trail - f_.r_inst, bins=bins, color=RED, alpha=0.75, label=f"24-h means (n={len(f_)})", density=True)
a2.axvline(0, color=INK, lw=0.6)
a2.set_xlabel("r(model 24-h mean) − r(model same hour)"); a2.set_ylabel("density")
a2.legend(fontsize=6, loc="upper left", bbox_to_anchor=(0.50, 1.0), handlelength=1.0)
for sp in ("top", "right"): a2.spines[sp].set_visible(False)
a2.text(-0.18, 1.08, "b", transform=a2.transAxes, fontsize=9, fontweight="bold")
save(fig, "Fig2_groundtruth_impact")

# ---------- TOC graphic (8.25 cm x 4.45 cm per ACS)
fig = plt.figure(figsize=(3.25, 1.75)); ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
box = dict(boxstyle="round,pad=0.35", fc="#f4f4f4", ec="#9a9a9a", lw=0.6)
ax.text(0.03, 0.78, "agency\nhourly PM", fontsize=6.5, ha="left", va="center", bbox=box)
ax.text(0.30, 0.78, "AQI basis:\n24-h running\nmean", fontsize=6.5, ha="left", va="center", bbox=dict(box, fc="#fde9e7", ec=RED))
ax.text(0.58, 0.78, "open archive\n(served as\nhourly records)", fontsize=6.5, ha="left", va="center", bbox=box)
for x0, x1 in ((0.20, 0.29), (0.49, 0.57)):
    ax.annotate("", (x1, 0.78), (x0, 0.78), arrowprops=dict(arrowstyle="->", lw=0.8, color=INK2))
ax.text(0.83, 0.78, "TR 68%\nTH 40%\nCL 37%\nAU 21%", fontsize=6.5, ha="left", va="center", color=RED, fontweight="bold")
ax.text(0.03, 0.30, "Model skill against these series:\nr = 0.22 if compared hour by hour,\nr = 0.43 once averaged alike", fontsize=6.5, ha="left", va="center", color=INK)
save(fig, "TOC_graphic")
print("figures written")
