"""Render the corridor verdict map for the full S1 SSO sweep (Fig. F4-style).

Reads experiments/corridors/full_sweep_s1_sso500_mc2000.json plus the
pinned Natural Earth data; draws the real coastline, verdict-colored
azimuth rays, the 3-sigma stage-drop ellipse of the nominal azimuth, and
the settlements >= 1000 hab in frame.
"""

import json
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
sweep = json.loads((ROOT / "experiments/corridors/full_sweep_s1_sso500_mc2000.json").read_text())
coast = json.loads((ROOT / "data/raw/ne_10m_coastline.geojson").read_text(encoding="utf-8"))
pop = json.loads(
    (ROOT / "data/raw/ne_10m_populated_places_simple.geojson").read_text(encoding="utf-8")
)

LON0, LON1, LAT0, LAT1 = -87.0, -78.0, -13.0, 1.5
SITE = (-80.9, -2.2)

fig, ax = plt.subplots(figsize=(8.0, 10.5))

for feat in coast["features"]:
    g = feat["geometry"]
    lines = g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]
    for line in lines:
        xy = np.asarray(line)
        m = (
            (xy[:, 0] > LON0 - 2) & (xy[:, 0] < LON1 + 2)
            & (xy[:, 1] > LAT0 - 2) & (xy[:, 1] < LAT1 + 2)
        )
        if m.any():
            ax.plot(xy[:, 0], xy[:, 1], color="#7a8b99", lw=0.9, zorder=2)

plotted_pop = False
for feat in pop["features"]:
    p = feat["properties"]
    pm = p.get("pop_max") or 0
    lon, lat = feat["geometry"]["coordinates"][:2]
    if pm >= 1000 and LON0 < lon < LON1 and LAT0 < lat < LAT1:
        ax.plot(lon, lat, ".", ms=3.5, color="#b0771e", zorder=3,
                label="Settlement >= 1000 hab (GHSL/NE)" if not plotted_pop else None)
        plotted_pop = True

VC = {"GREEN": "#228833", "AMBER": "#ccbb44", "RED": "#cc3311"}
ray_km = 900.0
for v in sweep["verdicts"]:
    az = np.deg2rad(v["azimuth_deg"])
    dlat = ray_km / 111.32 * np.cos(az)
    dlon = ray_km / (111.32 * np.cos(np.deg2rad(SITE[1]))) * np.sin(az)
    ax.plot([SITE[0], SITE[0] + dlon], [SITE[1], SITE[1] + dlat],
            color=VC[v["verdict"]], lw=2.0, alpha=0.85, zorder=4)
    ax.annotate(f"{v['azimuth_deg']:.0f}", (SITE[0] + dlon, SITE[1] + dlat),
                fontsize=6.5, color=VC[v["verdict"]], ha="center")

ax.plot(*SITE, marker="*", ms=17, color="#1c2733", zorder=6, ls="none",
        label="S1 Santa Elena")
ax.plot(-81.3, -4.6, "s", ms=6, color="#cc3311", zorder=6, ls="none",
        label="Talara bulge (violation cluster)")

from matplotlib.lines import Line2D

handles, labels = ax.get_legend_handles_labels()
handles += [Line2D([], [], color=c, lw=2.5) for c in VC.values()]
labels += [f"{k} azimuth" for k in VC]
ax.legend(handles, labels, fontsize=8, loc="lower left")
ax.set_xlim(LON0, LON1)
ax.set_ylim(LAT0, LAT1)
ax.set_aspect("equal")
ax.grid(alpha=0.25)
ax.set_xlabel("Longitude [deg]")
ax.set_ylabel("Latitude [deg]")
ax.set_title(
    "S1 south corridor sweep 185-200 deg, N=2000 LHS per azimuth\n"
    "verdicts vs Natural Earth coastline + settlements (prefeasibility rules)"
)
fig.text(0.01, 0.005,
         "3-DOF feasibility simulation - EQLS | eqls corridors --site s1 --sweep 185:200:1 --mc 2000",
         fontsize=7, color="#555")
fig.tight_layout()
out = ROOT / "experiments/showcase/corridor_verdict_map.png"
fig.savefig(out, dpi=170)
print("saved", out)
