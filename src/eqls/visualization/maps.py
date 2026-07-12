"""Interactive corridor/ground-track maps (folium, optional dependency).

Everything drawn here respects the publication policy: IIP traces are
pre-quantized via corridors.iip.published_trace and dispersions arrive
only as aggregated ellipses.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

_VERDICT_COLORS = {"GREEN": "#228833", "AMBER": "#ccbb44", "RED": "#cc3311"}


def corridor_map(
    site_lat_deg: float,
    site_lon_deg: float,
    verdicts: list,
    out_html: str | Path,
    iip_traces: dict[float, dict] | None = None,
    ellipses: list | None = None,
    ray_length_km: float = 800.0,
) -> Path:
    """Folium map: azimuth fan colored by verdict + published IIP traces.

    Parameters
    ----------
    verdicts : list of AzimuthVerdict
    iip_traces : dict azimuth_deg -> published GeoJSON Feature (quantized)
    ellipses : list of DispersionEllipse (aggregated only)
    """
    import folium

    m = folium.Map(location=[site_lat_deg, site_lon_deg], zoom_start=6, tiles="OpenStreetMap")
    folium.Marker(
        [site_lat_deg, site_lon_deg], tooltip="Launch site",
        icon=folium.Icon(color="blue", icon="rocket", prefix="fa"),
    ).add_to(m)
    for v in verdicts:
        az = np.deg2rad(v.azimuth_deg)
        dlat = ray_length_km / 111.32 * np.cos(az)
        dlon = ray_length_km / (111.32 * np.cos(np.deg2rad(site_lat_deg))) * np.sin(az)
        folium.PolyLine(
            [[site_lat_deg, site_lon_deg], [site_lat_deg + dlat, site_lon_deg + dlon]],
            color=_VERDICT_COLORS.get(v.verdict, "#888888"), weight=2, opacity=0.8,
            tooltip=f"az {v.azimuth_deg:.1f} deg: {v.verdict} — " + "; ".join(v.causes or ["ok"]),
        ).add_to(m)
    if iip_traces:
        for az, feat in iip_traces.items():
            coords = [[c[1], c[0]] for c in feat["geometry"]["coordinates"]]
            folium.PolyLine(coords, color="#555555", weight=1.5, dash_array="4",
                            tooltip=f"IIP trace az {az:.0f} deg (quantized 0.1 deg)").add_to(m)
    if ellipses:
        for e in ellipses:
            poly = e.polygon_lonlat()
            folium.Polygon(
                [[p[1], p[0]] for p in poly], color="#aa3377", weight=1, fill=True,
                fill_opacity=0.08,
                tooltip=f"{e.k_sigma:.0f}-sigma stage-drop ellipse (n={e.n_samples})",
            ).add_to(m)
    folium.map.Marker(
        [site_lat_deg + 6, site_lon_deg],
        icon=folium.DivIcon(html="<div style='font-size:10px;color:#555'>"
                                 "3-DOF feasibility simulation — EQLS</div>"),
    ).add_to(m)
    out = Path(out_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    m.save(str(out))
    return out
