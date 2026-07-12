"""Aggregated dispersion ellipses for stage-drop zones.

Convention: the "k-sigma ellipse" is the contour of the fitted bivariate
normal at Mahalanobis distance k (semi-axes = k * sqrt(eigenvalues of
the sample covariance)). Coverage for 2-D: 1 sigma 39.3 %, 2 sigma
86.5 %, 3 sigma 98.9 %.

The fit is performed in a local azimuthal-equidistant projection centered
on the sample mean (pyproj when available, flat-earth small-area fallback
otherwise), then mapped back to geographic coordinates. Published output
rounds the center to 0.1 deg (dual-use rule); axes/orientation are
aggregate statistics and are reported at 1 km / 1 deg resolution.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

try:
    from pyproj import Transformer

    _HAS_PYPROJ = True
except ImportError:  # pragma: no cover
    _HAS_PYPROJ = False


@dataclass(frozen=True)
class DispersionEllipse:
    """One aggregated k-sigma dispersion ellipse."""

    k_sigma: float
    center_lat_deg: float
    center_lon_deg: float
    semi_major_km: float
    semi_minor_km: float
    orientation_deg: float  # major-axis azimuth, clockwise from north
    n_samples: int

    def polygon_lonlat(self, n_points: int = 90) -> np.ndarray:
        """Ellipse outline as (n, 2) [lon, lat] degrees."""
        th = np.linspace(0, 2 * np.pi, n_points)
        a = self.semi_major_km * 1000.0
        b = self.semi_minor_km * 1000.0
        ang = np.deg2rad(90.0 - self.orientation_deg)  # to math convention (E=0)
        x = a * np.cos(th) * np.cos(ang) - b * np.sin(th) * np.sin(ang)
        y = a * np.cos(th) * np.sin(ang) + b * np.sin(th) * np.cos(ang)
        lon, lat = _local_to_geo(x, y, self.center_lat_deg, self.center_lon_deg)
        return np.column_stack([lon, lat])

    def published(self) -> dict:
        """Aggregate record at publication resolution (RNF3)."""
        return {
            "k_sigma": self.k_sigma,
            "center_lat_deg": round(self.center_lat_deg, 1),
            "center_lon_deg": round(self.center_lon_deg, 1),
            "semi_major_km": round(self.semi_major_km, 0),
            "semi_minor_km": round(self.semi_minor_km, 0),
            "orientation_deg": round(self.orientation_deg, 0),
            "n_samples": self.n_samples,
            "note": "aggregated 3-DOF prefeasibility dispersion; not operational",
        }


def _geo_to_local(lat_deg, lon_deg, lat0, lon0):
    if _HAS_PYPROJ:
        tr = Transformer.from_crs(
            "EPSG:4326", f"+proj=aeqd +lat_0={lat0} +lon_0={lon0} +units=m", always_xy=True
        )
        return tr.transform(lon_deg, lat_deg)
    # flat-earth fallback (adequate for <500 km extents at low latitude)
    x = np.deg2rad(np.asarray(lon_deg) - lon0) * 6378137.0 * np.cos(np.deg2rad(lat0))
    y = np.deg2rad(np.asarray(lat_deg) - lat0) * 6378137.0
    return x, y


def _local_to_geo(x, y, lat0, lon0):
    if _HAS_PYPROJ:
        tr = Transformer.from_crs(
            f"+proj=aeqd +lat_0={lat0} +lon_0={lon0} +units=m", "EPSG:4326", always_xy=True
        )
        return tr.transform(x, y)
    lon = lon0 + np.rad2deg(np.asarray(x) / (6378137.0 * np.cos(np.deg2rad(lat0))))
    lat = lat0 + np.rad2deg(np.asarray(y) / 6378137.0)
    return lon, lat


def fit_ellipses(
    lat_deg: np.ndarray, lon_deg: np.ndarray, k_sigmas: tuple[float, ...] = (1.0, 2.0, 3.0)
) -> list[DispersionEllipse]:
    """Fit k-sigma dispersion ellipses to scattered impact points.

    Parameters
    ----------
    lat_deg, lon_deg : ndarray
        Sample impact coordinates [deg]. NaNs are dropped (and counted out).
    """
    lat = np.asarray(lat_deg, dtype=float)
    lon = np.asarray(lon_deg, dtype=float)
    ok = np.isfinite(lat) & np.isfinite(lon)
    lat, lon = lat[ok], lon[ok]
    n = lat.size
    if n < 3:
        raise ValueError(f"need >= 3 valid impact points, got {n}")
    lat0, lon0 = float(np.mean(lat)), float(np.mean(lon))
    x, y = _geo_to_local(lat, lon, lat0, lon0)
    xy = np.column_stack([x, y])
    cov = np.cov(xy.T)
    evals, evecs = np.linalg.eigh(cov)  # ascending
    order = np.argsort(evals)[::-1]
    evals, evecs = evals[order], evecs[:, order]
    major = evecs[:, 0]
    orientation = (np.rad2deg(np.arctan2(major[0], major[1]))) % 180.0  # az from north
    out = []
    for k in k_sigmas:
        out.append(
            DispersionEllipse(
                k_sigma=float(k),
                center_lat_deg=lat0,
                center_lon_deg=lon0,
                semi_major_km=float(k * np.sqrt(max(evals[0], 0.0)) / 1000.0),
                semi_minor_km=float(k * np.sqrt(max(evals[1], 0.0)) / 1000.0),
                orientation_deg=float(orientation),
                n_samples=int(n),
            )
        )
    return out
