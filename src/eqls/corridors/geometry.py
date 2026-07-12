"""Geospatial distances for corridor assessment.

Uses shapely + pyproj when available; degrades to a great-circle
fallback against user-supplied GeoJSON geometries otherwise. Geodata
(Natural Earth coastlines, GHSL population) must be downloaded by the
user (see data/VERSIONS.md); nothing is fetched implicitly.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from ..constants import R_EARTH_EQ

try:  # optional geo stack
    import shapely.geometry as sgeom
    from shapely.strtree import STRtree

    _HAS_SHAPELY = True
except ImportError:  # pragma: no cover
    _HAS_SHAPELY = False


def haversine_km(lat1, lon1, lat2, lon2) -> np.ndarray:
    """Great-circle distance [km] between points given in degrees."""
    la1, lo1, la2, lo2 = map(np.radians, (lat1, lon1, lat2, lon2))
    dla, dlo = la2 - la1, lo2 - lo1
    a = np.sin(dla / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin(dlo / 2) ** 2
    return 2 * (R_EARTH_EQ / 1000.0) * np.arcsin(np.sqrt(a))


class GeometrySet:
    """A set of reference geometries (coastlines or populated places).

    Parameters
    ----------
    geojson_path : Path
        GeoJSON file with the geometries (LineString/Polygon/Point).
    """

    def __init__(self, geojson_path: str | Path) -> None:
        import json

        path = Path(geojson_path)
        if not path.exists():
            raise FileNotFoundError(
                f"geodata file not found: {path}. Download it per data/VERSIONS.md; "
                "EQLS never fetches geodata implicitly."
            )
        with open(path, encoding="utf-8") as f:
            gj = json.load(f)
        feats = gj["features"] if gj.get("type") == "FeatureCollection" else [gj]
        self.features = feats
        self._tree = None
        if _HAS_SHAPELY:
            self._geoms = [sgeom.shape(f["geometry"]) for f in feats]
            self._tree = STRtree(self._geoms)

    def min_distance_km(self, lat_deg: np.ndarray, lon_deg: np.ndarray) -> np.ndarray:
        """Minimum distance [km] from each (lat, lon) point to the geometry set.

        Notes
        -----
        With shapely available, distances are computed in degrees on the
        nearest geometry and converted at the local metric scale (adequate
        for the near-equatorial corridors of this study; declared
        resolution ~1 km [E]). Without shapely, distances are evaluated
        against geometry vertices only (coarser; upper bound error is the
        vertex spacing of the dataset).
        """
        lat = np.atleast_1d(np.asarray(lat_deg, dtype=float))
        lon = np.atleast_1d(np.asarray(lon_deg, dtype=float))
        out = np.full(lat.shape, np.inf)
        if _HAS_SHAPELY and self._tree is not None:
            for i, (la, lo) in enumerate(zip(lat, lon)):
                if not np.isfinite(la):
                    continue
                p = sgeom.Point(lo, la)
                nearest = self._tree.nearest(p)
                geom = self._geoms[nearest] if isinstance(nearest, (int, np.integer)) else nearest
                d_deg = p.distance(geom)
                # convert deg -> km at local latitude (equirectangular scale)
                out[i] = d_deg * 111.32 * max(np.cos(np.radians(la)), 0.2)
        else:  # pragma: no cover - fallback path
            verts = []
            for f in self.features:
                verts.extend(_iter_vertices(f["geometry"]))
            v = np.array(verts)  # (n, 2) lon, lat
            for i, (la, lo) in enumerate(zip(lat, lon)):
                if not np.isfinite(la):
                    continue
                out[i] = float(np.min(haversine_km(la, lo, v[:, 1], v[:, 0])))
        return out


def _iter_vertices(geom: dict):
    t, c = geom["type"], geom["coordinates"]
    if t == "Point":
        yield c
    elif t in ("LineString", "MultiPoint"):
        yield from c
    elif t in ("Polygon", "MultiLineString"):
        for ring in c:
            yield from ring
    elif t == "MultiPolygon":
        for poly in c:
            for ring in poly:
                yield from ring
