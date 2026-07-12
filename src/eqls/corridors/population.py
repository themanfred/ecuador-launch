"""Populated-places layer for corridor verdicts.

Uses a GeoJSON of populated places (e.g. Natural Earth
``ne_10m_populated_places`` filtered to the region, or GHSL-derived
centroids) with a population attribute. The dataset version must be
pinned in data/VERSIONS.md. The settlement-size threshold (H2: >1000
inhabitants) is configurable.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .geometry import GeometrySet, haversine_km


class PopulationLayer:
    """Populated places with population filtering."""

    def __init__(self, geojson_path: str | Path, min_population: int = 1000) -> None:
        path = Path(geojson_path)
        if not path.exists():
            raise FileNotFoundError(
                f"population geodata not found: {path}. See data/VERSIONS.md."
            )
        with open(path, encoding="utf-8") as f:
            gj = json.load(f)
        pts = []
        for feat in gj.get("features", []):
            props = feat.get("properties", {})
            pop = next(
                (props[k] for k in ("POP_MAX", "pop_max", "population", "pop")
                 if props.get(k) is not None),
                0,
            )
            if pop >= min_population and feat["geometry"]["type"] == "Point":
                lon, lat = feat["geometry"]["coordinates"][:2]
                pts.append((lat, lon, pop))
        self.points = np.array([(p[0], p[1]) for p in pts]) if pts else np.zeros((0, 2))
        self.populations = np.array([p[2] for p in pts]) if pts else np.zeros(0)
        self.min_population = min_population

    def min_distance_km(self, lat_deg: np.ndarray, lon_deg: np.ndarray) -> np.ndarray:
        """Minimum distance [km] from each query point to any settlement."""
        lat = np.atleast_1d(np.asarray(lat_deg, dtype=float))
        lon = np.atleast_1d(np.asarray(lon_deg, dtype=float))
        out = np.full(lat.shape, np.inf)
        if self.points.shape[0] == 0:
            return out
        for i, (la, lo) in enumerate(zip(lat, lon)):
            if np.isfinite(la):
                out[i] = float(
                    np.min(haversine_km(la, lo, self.points[:, 0], self.points[:, 1]))
                )
        return out
