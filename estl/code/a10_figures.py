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
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.edgecolor": "#b8b8b8", "axes.linewidth": 0.6,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "pdf.fonttype": 42,
                     "legend.frameon": False, "legend.fontsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8,
                     "axes.labelsize": 8, "axes.titlesize": 8})
MINFONT = 8   # ES&T Letters: no text smaller than 8 pt at print size (figures are drawn at print size, 7.0 in wide)

def save(fig, name):
    fig.savefig(os.path.join(F, name + ".png"), dpi=600); fig.savefig(os.path.join(F, name + ".pdf")); plt.close(fig)

# ---------- Figure 1
g = pd.read_csv(os.path.join(D, "geo_index_cc.csv"))
g = g[(g.lat - g.lon).abs() >= 0.001]          # lat copied into lon in the source record: not plotted
cen = pd.read_csv(os.path.join(R, "a8_census_TH_TR_CL_AU_AE_series.csv"))
main = pd.read_csv(os.path.join(R, "a2_main_15000_series.csv"))
ci = json.load(open(os.path.join(R, "a9_cluster_ci.json")))
flag_loc = set(cen[cen.rm_strict].location_id) | set(main[main.rm_strict].location_id)
fig = plt.figure(figsize=(7.0, 3.0))
ax = fig.add_axes([0.0, 0.10, 0.62, 0.86])
ax.scatter(g.lon, g.lat, s=0.15, c=MUTED, lw=0, rasterized=True)
fl = g[g.location_id.isin(flag_loc)]
ax.scatter(fl.lon, fl.lat, s=9, c=RED, lw=0.25, edgecolors="white", zorder=3, rasterized=True)
ax.set_xlim(-180, 180); ax.set_ylim(-58, 80); ax.set_aspect(1.15); ax.axis("off")
ax.text(0.0, 1.0, "a", transform=ax.transAxes, fontsize=10, fontweight="bold", va="top")
h1 = ax.scatter([], [], s=6, c=MUTED, lw=0); h2 = ax.scatter([], [], s=12, c=RED, lw=0)
ax.legend([h1, h2], [f"archive location ({len(g):,})", f"with a 24-h running-mean PM series ({len(fl):,})"],
          loc="upper left", bbox_to_anchor=(0.0, -0.01), ncol=2, handletextpad=0.2, columnspacing=1.0, borderaxespad=0)
bx = fig.add_axes([0.80, 0.17, 0.17, 0.75])
rows = [("Türkiye", ci["census"]["TR"]), ("Thailand", ci["census"]["TH"]), ("Chile", ci["census"]["CL"]), ("Australia", ci["census"]["AU"])]
y = np.arange(len(rows) + 1)[::-1]
for yy, (lab, v) in zip(y[:-1], rows):
    s, (lo, hi) = v["rm_strict"]["share"], v["rm_strict"]["ci"]
    bx.barh(yy, 100 * s, color=RED, height=0.62)
    bx.errorbar(100 * s, yy, xerr=[[100 * (s - lo)], [100 * (hi - s)]], color=INK, lw=0.7, capsize=1.5)
    bx.text(100 * hi + 3, yy, f"{100*s:.0f}%", va="center", color=INK2)
m = ci["main"]["rm_strict"]
bx.barh(y[-1], 100 * m["share"], color=MUTED, height=0.62)
bx.text(100 * m["share"] + 3, y[-1], f"{100*m['share']:.1f}%", va="center", color=INK2)
bx.set_yticks(y); bx.set_yticklabels([f"{r[0]} ({r[1]['rm_strict']['series']})" for r in rows] + [f"115 countries\n({len(main):,})"])
bx.set_xlim(0, 100); bx.set_xticks([0, 50, 100]); bx.set_xlabel("24-h running means (%)")
for sp in ("top", "right"): bx.spines[sp].set_visible(False)
bx.text(-1.0, 1.06, "b", transform=bx.transAxes, fontsize=10, fontweight="bold", va="top")
save(fig, "Fig1_map_shares")

# ---------- Figure 2
a = pd.read_csv(os.path.join(D, "groundtruth", "act_Civic_202609.csv"), parse_dates=["t"]).set_index("t")
o = pd.read_csv(os.path.join(D, "groundtruth", "openaq_9466_202609.csv")); o["t"] = pd.to_datetime(o.datetime, utc=True)
o = o[o.parameter == "pm25"].set_index("t").value.sort_index(); o = o[~o.index.duplicated()]
w0, w1 = pd.Timestamp("2026-09-08", tz="UTC"), pd.Timestamp("2026-09-15", tz="UTC")
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 2.8), gridspec_kw=dict(width_ratios=[1.45, 1], wspace=0.30, left=0.075, right=0.985, bottom=0.17, top=0.78))
aa = a.loc[w0:w1]; oo = o.loc[w0:w1]
a1.plot(aa.index, aa.pm2_5_1_hr, color=MUTED, lw=0.8, label="agency 1-h")
a1.plot(aa.index, aa.pm2_5, color=BLUE, lw=1.6, label="agency 24-h (AQI basis)")
a1.plot(oo.index, oo.values, color=ORANGE, lw=0.9, ls=(0, (2, 1.5)), label="OpenAQ archive")
gt = json.load(open(os.path.join(R, "a7_groundtruth_act.json")))["Civic_pm25"]
a1.set_ylabel("PM$_{2.5}$ (µg m$^{-3}$)")
a1.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=3, handlelength=1.4, columnspacing=0.8, borderaxespad=0.2)
a1.text(0.99, 0.97, f"archive vs 24-h: r = {gt['r_vs_aqi_basis']:.5f}\narchive vs 1-h: r = {gt['r_vs_1h']:.2f}",
        transform=a1.transAxes, ha="right", va="top", color=INK2)
a1.xaxis.set_major_locator(matplotlib.dates.DayLocator(interval=2)); a1.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
for sp in ("top", "right"): a1.spines[sp].set_visible(False)
a1.text(-0.11, 1.22, "a", transform=a1.transAxes, fontsize=10, fontweight="bold")
im = pd.read_csv(os.path.join(R, "a5_main_series.csv"))
f_ = im[im.kind == "flagged"].dropna(subset=["r_inst", "r_trail"]); u_ = im[im.kind == "unflagged"].dropna(subset=["r_inst", "r_trail"])
bins = np.arange(-0.4, 0.81, 0.05)
a2.hist(u_.r_trail - u_.r_inst, bins=bins, color=MUTED, alpha=0.8, label=f"other ({len(u_)})", density=True)
a2.hist(f_.r_trail - f_.r_inst, bins=bins, color=RED, alpha=0.75, label=f"24-h means ({len(f_)})", density=True)
a2.axvline(0, color=INK, lw=0.6)
a2.set_xlabel("change in r, model averaged over 24 h"); a2.set_ylabel("density")
a2.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=2, handlelength=1.0, columnspacing=0.8, borderaxespad=0.2)
for sp in ("top", "right"): a2.spines[sp].set_visible(False)
a2.text(-0.2, 1.22, "b", transform=a2.transAxes, fontsize=10, fontweight="bold")
save(fig, "Fig2_groundtruth_impact")

# ---------- TOC graphic (ACS: 3.25 x 1.75 in, essence without specific results, not a copy of a figure)
# left: where (flagged locations, country names); right: what (Canberra, 23-27 Sep 2026, a window not shown in Fig. 2a)
fig = plt.figure(figsize=(3.25, 1.75))
fig.text(0.5, 0.93, "agency 1-h  \u2192  24-h AQI mean  \u2192  archive 'hourly'", ha="center", va="center", color=INK)
ax = fig.add_axes([0.0, 0.03, 0.60, 0.80])
ax.scatter(g.lon, g.lat, s=0.06, c="#cfcfcf", lw=0, rasterized=True)
ax.scatter(fl.lon, fl.lat, s=28, c=RED, alpha=0.12, lw=0, rasterized=True, zorder=2)
ax.scatter(fl.lon, fl.lat, s=2.0, c=RED, lw=0, rasterized=True, zorder=3)
ax.set_xlim(-170, 180); ax.set_ylim(-56, 72); ax.set_aspect(1.1); ax.axis("off")
for name, (x, y_, ha_) in {"T\u00fcrkiye": (35, 64, "center"), "Thailand": (92, 13, "right"), "Chile": (-124, -40, "center"), "Australia": (118, -50, "center")}.items():
    ax.text(x, y_, name, color=RED, fontweight="bold", ha=ha_, va="center")
t0, t1 = pd.Timestamp("2026-09-23", tz="UTC"), pd.Timestamp("2026-09-27", tz="UTC")
h1, ar = a.loc[t0:t1, "pm2_5_1_hr"], o.loc[t0:t1]
sx = fig.add_axes([0.63, 0.24, 0.35, 0.52])
sx.plot(h1.index, h1.values, color="#a6a6a6", lw=0.7)
sx.plot(ar.index, ar.values, color=RED, lw=1.8)
sx.set_xticks([]); sx.set_yticks([]); sx.set_xlim(t0, t1)
for sp in ("top", "right", "left"): sx.spines[sp].set_visible(False)
sx.spines["bottom"].set_color("#a6a6a6")
fig.text(0.63, 0.80, "1-h", color=INK2, va="center")
fig.text(0.63, 0.13, "'hourly'", color=RED, fontweight="bold", va="center")
fig.text(0.98, 0.13, "Canberra", color=INK2, ha="right", va="center")
save(fig, "TOC_graphic")
from PIL import Image
Image.open(os.path.join(F, "TOC_graphic.png")).convert("RGB").resize((975, 525), Image.LANCZOS).save(
    os.path.join(F, "TOC_graphic.tif"), dpi=(300, 300), compression="tiff_lzw")
print("figures written")
