"""ERA5 access layer (decoupled; cdsapi is an optional dependency).

Credentials are NEVER stored in the repository — cdsapi reads
``~/.cdsapirc``. Downloads are cached under ``data/raw/era5/`` and every
retrieval is recorded (dataset, variables, period, resolution, request
hash) in a sidecar JSON for provenance. Unit tests never download; they
use synthetic fixtures.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


DEFAULT_VARIABLES = [
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
    "total_precipitation",
    "total_cloud_cover",
    "convective_available_potential_energy",
    "2m_temperature",
]


def request_hash(request: dict) -> str:
    """Stable hash of a CDS request for cache naming."""
    return hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()[:12]


def fetch_era5(
    request: dict,
    cache_dir: str | Path = "data/raw/era5",
    dataset: str = "reanalysis-era5-single-levels",
) -> Path:
    """Download (or reuse cached) ERA5 data for ``request``.

    Returns the path to the NetCDF file. Raises ImportError with an
    actionable message when cdsapi is unavailable.
    """
    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    h = request_hash({"dataset": dataset, **request})
    target = cache / f"era5_{h}.nc"
    meta = cache / f"era5_{h}.provenance.json"
    if target.exists():
        return target
    try:
        import cdsapi
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "cdsapi is required to download ERA5 data: pip install cdsapi "
            "and configure ~/.cdsapirc (never commit credentials)."
        ) from exc
    client = cdsapi.Client()
    client.retrieve(dataset, {"format": "netcdf", **request}, str(target))
    meta.write_text(
        json.dumps({"dataset": dataset, "request": request, "hash": h}, indent=1),
        encoding="utf-8",
    )
    return target


def open_dataset(path: str | Path):
    """Open a cached ERA5 NetCDF with xarray (optional dependency)."""
    try:
        import xarray as xr
    except ImportError as exc:  # pragma: no cover
        raise ImportError("xarray is required to read ERA5 files: pip install xarray netcdf4") from exc
    return xr.open_dataset(path)
