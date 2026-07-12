# Data versions (pinned)

EQLS never downloads geodata implicitly. Download the datasets below,
record the exact version/date here, and (optionally) track them with DVC.
Verdicts depend on data versions: a corridor result is only reproducible
with the same pinned data.

| Dataset | Version to pin | Use | Where |
|---|---|---|---|
| Natural Earth 10m coastline | v5.1.1 (record download date) | coast clearance (H2/H3) | `data/raw/ne_10m_coastline.geojson` |
| Natural Earth 10m populated places | v5.1.1 | settlement clearance (>1000 hab.) | `data/raw/ne_10m_populated_places.geojson` |
| GHSL population grid (GHS-POP) | R2023A, 1 km | population overflight (optional refinement) | `data/raw/ghsl/` |
| ERA5 single levels (hourly) | CDS retrieval date + request hash | H4 climate availability | `data/raw/era5/` (auto-cached with sidecar provenance JSON) |

## How to obtain

- Natural Earth: <https://www.naturalearthdata.com/downloads/> (public domain).
  Convert shapefiles to GeoJSON, e.g. with `ogr2ogr -f GeoJSON out.geojson in.shp`.
- GHSL: <https://ghsl.jrc.ec.europa.eu/download.php> (CC-BY 4.0).
- ERA5: via `eqls.climate.era5.fetch_era5` (requires a free Copernicus CDS
  account and `~/.cdsapirc`; NEVER commit credentials).

## Record of pinned versions

| Date (UTC) | Dataset | Version | SHA-256 | Recorded by |
|---|---|---|---|---|
| 2026-07-11 | Natural Earth 10m coastline (GeoJSON, nvkelso/natural-earth-vector@master) | v5.x | 6f75ae0e0de157b14946e2255eb1f5486d9a13819032e26d4610852d296788f6 | EQLS setup |
| 2026-07-11 | Natural Earth 10m populated places simple (GeoJSON, same repo) | v5.x | fd3fa867a320cbd5c5b6bb5bc550afeec2939fb2cef688e508007282a55ac42f | EQLS setup |
