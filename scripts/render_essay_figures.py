"""Essay figures (plain-language, general audience) for the Aeon piece.

Design: validated 2-color palette (#3b6fd4 measure-blue, #cc3311
highlight-red, neutral ink grays), thin marks, direct labels, recessive
axes. All values regenerate from frozen EQLS runs.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "blog" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

BLUE = "#3b6fd4"
RED = "#cc3311"
INK = "#232a31"
MUT = "#6b7680"
GRID = "#e3e6e2"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11,
    "axes.edgecolor": GRID, "axes.labelcolor": INK,
    "text.color": INK, "xtick.color": MUT, "ytick.color": MUT,
    "figure.facecolor": "white", "axes.facecolor": "white",
})


# ---------------------------------------------------------------- Fig A
def fig_payload_bars():
    labels = [
        "East, from a Pacific platform\n(the mission Ecuador can't host from land)",
        "East, from Kourou\n(the incumbent, same latitude)",
        "South to sun-synchronous orbit,\nfrom Santa Elena (Ecuador's real market)",
    ]
    values = [474.5, 473.5, 254.4]
    fig, ax = plt.subplots(figsize=(8.6, 3.4))
    y = np.arange(len(values))[::-1]
    ax.barh(y, values, height=0.52, color=BLUE, zorder=3)
    for yi, v in zip(y, values):
        ax.text(v + 6, yi, f"{v:.0f} kg", va="center", ha="left",
                fontsize=12, fontweight="bold", color=INK)
    ax.set_yticks(y, labels, fontsize=10)
    ax.set_xlim(0, 560)
    ax.xaxis.set_visible(False)
    for s in ("top", "right", "bottom", "left"):
        ax.spines[s].set_visible(False)
    ax.annotate("same rocket, half the payload", xy=(262, y[2] - 0.28),
                xytext=(300, y[2] - 0.66), fontsize=10.5, color=RED,
                va="center", ha="left",
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.2))
    ax.set_ylim(-1.0, 2.6)
    ax.set_title("Payload to a 500 km orbit, same 24-tonne rocket",
                 fontsize=13, loc="left", pad=14)
    fig.text(0.01, 0.02, "EQLS simulation [E]; payload solved by bisection at "
             "identical assumptions across sites", fontsize=8, color=MUT)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(OUT / "essay_fig1_payload.png", dpi=180)
    plt.close(fig)
    print("fig1 payload bars")


# ---------------------------------------------------------------- Fig C
def fig_running_start():
    lat = np.linspace(0, 60, 200)
    v = 465.1 * np.cos(np.deg2rad(lat))
    fig, ax = plt.subplots(figsize=(8.6, 4.0))
    ax.plot(lat, v, color=BLUE, lw=2, zorder=3)
    sites = [
        ("Ecuador (Santa Elena)", 2.2, (2, 14)),
        ("Kourou", 5.2, (10, -34)),
        ("Cape Canaveral", 28.5, (8, 10)),
        ("Vandenberg", 34.6, (10, -30)),
        ("Baikonur", 45.9, (8, 10)),
    ]
    for name, la, off in sites:
        vv = 465.1 * np.cos(np.deg2rad(la))
        ax.plot(la, vv, "o", ms=8, color=BLUE, mec="white", mew=1.5, zorder=4)
        ax.annotate(f"{name}\n{vv:.0f} m/s", (la, vv), textcoords="offset points",
                    xytext=off, fontsize=9, color=INK)
    ax.set_xlabel("Launch-site latitude [degrees]")
    ax.set_ylabel("Free eastward speed from Earth's spin [m/s]")
    ax.set_ylim(280, 500)
    ax.grid(alpha=0.35, lw=0.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_title("The 'running start': what the equator actually gives you",
                 fontsize=12.5, loc="left", pad=12)
    fig.text(0.01, 0.01, "465·cos(latitude) [D]; markers: real launch sites. "
             "The whole prize is ~1 % of the curve between Ecuador and Kourou.",
             fontsize=8, color=MUT)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT / "essay_fig2_runningstart.png", dpi=180)
    plt.close(fig)
    print("fig2 running start")


# ---------------------------------------------------------------- Fig D
def fig_tails():
    data = json.loads(
        (ROOT / "experiments/corridors/full_sweep_s1_sso500_mc2000.json").read_text()
    )
    az = [v["azimuth_deg"] for v in data["verdicts"]]
    p = [v["violation_probability"] * 100 for v in data["verdicts"]]
    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    ax.bar(az, p, width=0.62, color=BLUE, zorder=3)
    for a, pp in zip(az, p):
        ax.text(a, pp + 0.6, f"{pp:.0f}", ha="center", fontsize=8.5, color=MUT)
    ax.axhline(0.1, color=RED, lw=1.4, zorder=4)
    ax.annotate("what a licensable corridor needs: below 0.1 %\n(the red line — invisible at this scale)",
                xy=(min(az) + 0.2, 0.1), xytext=(min(az) - 0.4, 7.5), fontsize=9.5, color=RED,
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.1))
    ax.set_xlabel("Launch direction [degrees from north; 180 = due south]")
    ax.set_ylabel("Simulated flights whose falling stage\nlands too close to a coast [%]")
    ax.grid(axis="y", alpha=0.35, lw=0.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_title("Out of 2,000 imperfect flights per direction, how many\n"
                 "drop the booster within 50 km of a coastline?", fontsize=12, loc="left", pad=10)
    fig.text(0.01, 0.01, "EQLS Monte Carlo [E], N=2000 LHS per azimuth, literature "
             "dispersions; free-flight drops (real range safety would destroy "
             "off-course vehicles earlier).", fontsize=8, color=MUT)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT / "essay_fig4_tails.png", dpi=180)
    plt.close(fig)
    print("fig4 tails")


# ---------------------------------------------------------------- Fig B
def fig_needle_map():
    ell_file = ROOT / "experiments/_essay_ellipses.json"
    if not ell_file.exists():
        print("fig3 map SKIPPED (ellipse MC not finished)")
        return
    ells = json.loads(ell_file.read_text())
    coast = json.loads(
        (ROOT / "data/raw/ne_10m_coastline.geojson").read_text(encoding="utf-8")
    )
    fig, ax = plt.subplots(figsize=(7.2, 9.0))
    LON0, LON1, LAT0, LAT1 = -86.5, -78.5, -11.5, 0.8
    for feat in coast["features"]:
        g = feat["geometry"]
        linesets = g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]
        for line in linesets:
            xy = np.asarray(line)
            m = ((xy[:, 0] > LON0 - 2) & (xy[:, 0] < LON1 + 2)
                 & (xy[:, 1] > LAT0 - 2) & (xy[:, 1] < LAT1 + 2))
            if m.any():
                ax.plot(xy[:, 0], xy[:, 1], color=MUT, lw=1.0, zorder=2)
    # nominal ground track from the frozen SSO run
    import pandas as pd

    run = sorted((ROOT / "experiments/showcase").glob("s1_sso500*"))[-1]
    df = pd.read_parquet(run / "trajectory.parquet")
    ax.plot(np.round(df["lon_deg"], 1), np.round(df["lat_deg"], 1), "--",
            color=BLUE, lw=1.8, zorder=3, label="Flight path (nominal)")
    # dispersion ellipses (aggregated only, publication rule)
    for e in ells["ellipses"]:
        poly = np.asarray(e["polygon"])
        ax.plot(poly[:, 0], poly[:, 1], color=BLUE, lw=1.2,
                alpha=0.9 - 0.22 * e["k"], zorder=4)
        ax.fill(poly[:, 0], poly[:, 1], color=BLUE, alpha=0.05, zorder=3)
    ce = ells["ellipses"][0]
    ax.annotate("where the spent first stage falls\n(rings: 1σ, 2σ, 3σ of 1,000\nsimulated imperfect flights)",
                xy=(ce["center_lon"] + 1.2, ce["center_lat"]),
                xytext=(-84.9, -9.3), fontsize=9, color=INK,
                arrowprops=dict(arrowstyle="->", color=MUT, lw=1.0))
    ax.plot(-80.9, -2.2, marker="*", ms=17, color=INK, ls="none", zorder=6)
    ax.annotate("Santa Elena launch site", (-80.9, -2.2), textcoords="offset points",
                xytext=(8, 6), fontsize=10, fontweight="bold", color=INK)
    ax.plot(-81.3, -4.6, "o", ms=9, color=RED, zorder=6)
    ax.annotate("the Talara bulge, Peru —\nwestern-most point of the coast;\nshort-fall drops cluster here",
                (-81.3, -4.6), textcoords="offset points", xytext=(14, -8),
                fontsize=9.5, color=RED)
    ax.set_xlim(LON0, LON1)
    ax.set_ylim(LAT0, LAT1)
    ax.set_aspect("equal")
    ax.grid(alpha=0.25, lw=0.4)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_xlabel("Longitude [deg]")
    ax.set_ylabel("Latitude [deg]")
    ax.set_title("The needle's eye: Ecuador's southward corridor\nand where its uncertainty presses against Peru",
                 fontsize=12.5, loc="left", pad=12)
    fig.text(0.01, 0.005, "EQLS [E]: nominal track az 193.8°, stage-1 drop dispersion "
             "as aggregated ellipses (N=1000). Coastline: Natural Earth (pinned).",
             fontsize=8, color=MUT)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / "essay_fig3_needle.png", dpi=180)
    plt.close(fig)
    print("fig3 needle map")


if __name__ == "__main__":
    fig_payload_bars()
    fig_running_start()
    fig_tails()
    fig_needle_map()
