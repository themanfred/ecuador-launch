# EQLS — Ecuador Equatorial Launch Simulator

*Leer en español: [README.es.md](README.es.md)*

Open, reproducible **3-DOF + Monte Carlo** simulator that quantifies the
advantages and disadvantages of orbital launches from Ecuador (Santa
Elena `s1`, Pacific offshore platform `s7`) against reference sites
(Kourou, KSC, Vandenberg, Alcântara).

> **Scope disclaimer.** This is a civil *prefeasibility* tool: 3-DOF
> point-mass dynamics over a rotating Earth, open-loop parametric
> guidance, open-literature physics only (Vallado, Curtis, US Standard
> Atmosphere 1976). It is **not** an operational guidance tool: no
> 6-DOF, no closed-loop control, IIP traces published at >= 0.1 deg,
> dispersions only as aggregated ellipses.

## What it does

- 3-DOF ascent propagation in ECI (point-mass gravity + J2, US76
  atmosphere, rotating-atmosphere drag, pressure-interpolated thrust),
  DOP853 with rtol = atol = 1e-9 and explicit flight events.
- Delta-v budgets decomposed as gravity / aero / steering losses +
  Earth-rotation contribution, with a numerical closure check.
- Maximum payload per site x azimuth x orbit (bounded bisection).
- IIP traces and GREEN/AMBER/RED corridor classification against
  coastlines (Natural Earth) and populated places (>1000 inhabitants).
- LHS Monte Carlo dispersion campaigns with 1/2/3-sigma stage-drop
  ellipses (aggregated output only).
- ERA5 launch-window availability comparison (preliminary, H4).
- 3-D trajectory visualization (matplotlib static / plotly HTML),
  profile figures, folium corridor maps.
- Full provenance: resolved config + hash + seed + versions per run.

## Install

```bash
conda env create -f environment.yml
conda activate eqls
pip install -e .
# or, minimal:
pip install -e ".[io,viz,cli,dev]"
```

## Quick start

```bash
pytest -m "not slow" -q          # unit/integration tests
eqls validate --gates c0.1       # analytic-orbit gate (<1e-6)
eqls run configs/missions/s1_sso500.yaml
eqls visualize <run_id> --mode 3d
eqls visualize <run_id> --mode profile
eqls compare --sites s1 --sites s7 --sites kourou --orbit eq500
eqls corridors --site s1 --sweep 185:200:1
eqls reproduce fig-1             # figure registry (regeneration commands)
```

Every scenario is a YAML file under `configs/`; every run freezes its
resolved config, seed and provenance under `experiments/`.

## Validation gates (C0)

Campaigns C1-C5 must not run until C0 passes:

1. **C0.1** analytic circular orbit at 500 km (v = 7 612.6 m/s,
   T = 5 677 s) to < 1e-6 relative — automated in CI.
2. **C0.2** Electron-class SSO and **C0.3** Falcon 9-class LEO
   reproduction within 5 % on t_SECO and insertion velocity
   (`eqls validate --gates all`; see `docs/validation.md` for data
   provenance and current status).

## Data

Geodata (Natural Earth, GHSL) and ERA5 are **not** bundled; see
[data/VERSIONS.md](data/VERSIONS.md) for pinned versions and download
instructions. Never commit CDS credentials.

## Data labeling

All reported values are labeled `[D]` (published data), `[E]`
(computed estimate) or `[ASSUMPTION]` (modeling assumption), inherited
from the parent prefeasibility study.

## License

MIT — see [LICENSE](LICENSE).
