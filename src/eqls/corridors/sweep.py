"""Azimuth sweep -> corridor verdicts (CLI `eqls corridors`).

Every azimuth in the sweep receives a verdict with recorded causes;
unsafe azimuths are classified RED, never removed. Without geodata the
sweep still runs and returns AMBER verdicts flagged 'no geodata'
(distances = inf) so the pipeline is testable end to end.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
import yaml

from ..config import MissionConfig, OrbitTargetConfig, SiteConfig
from ..dynamics.propagator import AscentPropagator
from ..io.provenance import collect_provenance, make_run_id
from ..vehicle.models import Vehicle
from .classification import CorridorRules, classify_azimuth
from .geometry import GeometrySet
from .iip import compute_iip_trace, published_trace
from .population import PopulationLayer


def run_sweep(
    site_id: str,
    vehicle_id: str,
    orbit: str,
    azimuths: np.ndarray,
    coast_geojson: str | Path | None = None,
    population_geojson: str | Path | None = None,
    n_mc: int = 0,
    n_jobs: int = -1,
    configs_dir: str | Path = "configs",
    experiments_dir: str | Path = "experiments",
    rules: CorridorRules | None = None,
) -> dict:
    """Sweep launch azimuths and classify each one."""
    from ..compare import ORBIT_PRESETS, _load_yaml

    configs = Path(configs_dir)
    site = SiteConfig.model_validate(_load_yaml(configs / "sites" / f"{site_id}.yaml", "site"))
    veh = Vehicle.model_validate(
        _load_yaml(configs / "vehicles" / f"{vehicle_id}.yaml", "vehicle")
    )
    rules = rules or CorridorRules()
    coast = GeometrySet(coast_geojson) if coast_geojson else None
    pop = PopulationLayer(population_geojson) if population_geojson else None
    verdicts, traces = [], {}
    for az in np.atleast_1d(azimuths):
        mission = MissionConfig(
            name=f"sweep_{site_id}_{orbit}_{az:.1f}",
            site=site, vehicle=veh, azimuth_deg=float(az) % 360.0,
            target_orbit=OrbitTargetConfig(**ORBIT_PRESETS.get(orbit, ORBIT_PRESETS["polar500"])),
        )
        mission.guidance.pitchover_time_s = 9.3
        mission.guidance.pitch_kick_deg = 2.69
        mission.guidance.stage2_pitch0_deg = 26.1
        mission.guidance.stage2_pitch1_deg = -2.0
        mission.simulation.rtol = 1e-7
        mission.simulation.atol = 1e-7
        mission.simulation.sample_dt_s = 5.0
        traj = AscentPropagator(mission).fly()
        trace = compute_iip_trace(traj, veh.drag, stride=4)
        # distances during the critical phase (<100 km source altitude),
        # excluding the controlled launch danger area around the pad
        # (rules.launch_area_radius_km [ASSUMPTION] — at t=0 the IIP is
        # the pad itself)
        from .geometry import haversine_km

        crit = trace.source_altitude_m < rules.critical_phase_max_altitude_km * 1000.0
        d_from_pad = haversine_km(
            trace.lat_deg, trace.lon_deg, site.latitude_deg, site.longitude_deg
        )
        downrange = crit & (d_from_pad > rules.launch_area_radius_km) & trace.valid
        lat_c, lon_c = trace.lat_deg[downrange], trace.lon_deg[downrange]
        d_coast = (
            float(np.nanmin(coast.min_distance_km(lat_c, lon_c)))
            if coast is not None and downrange.any()
            else float("inf")
        )
        d_pop = (
            float(np.nanmin(pop.min_distance_km(lat_c, lon_c)))
            if pop is not None and downrange.any()
            else float("inf")
        )
        n_viol = None
        if n_mc > 0 and coast is not None:
            from ..stats.monte_carlo import run_campaign

            recs = run_campaign(mission, n_mc, n_jobs=n_jobs, stage1_only=True)
            lat_mc = np.array([r.get("stage1_drop_lat_deg", np.nan) for r in recs])
            lon_mc = np.array([r.get("stage1_drop_lon_deg", np.nan) for r in recs])
            d_mc = coast.min_distance_km(lat_mc, lon_mc)
            if pop is not None:
                d_mc = np.minimum(d_mc, pop.min_distance_km(lat_mc, lon_mc))
            bad = ~np.isfinite(lat_mc) | (d_mc < rules.min_coast_clearance_km)
            n_viol = int(np.sum(bad))
        v = classify_azimuth(
            float(az), d_coast, d_pop, rules,
            n_mc_violations=n_viol, n_mc_samples=n_mc if n_mc > 0 else None,
            data_uncertain=(coast is None or pop is None),
        )
        if coast is None:
            v.causes.append("no coastline geodata supplied (see data/VERSIONS.md)")
        if pop is None:
            v.causes.append("no population geodata supplied")
        verdicts.append(v)
        traces[float(az)] = published_trace(trace)
    import uuid

    rid = make_run_id(f"corridor_{site_id}_{orbit}", uuid.uuid4().hex)
    out_dir = Path(experiments_dir) / "corridors" / rid
    out_dir.mkdir(parents=True)
    payload = {
        "site": site_id, "orbit": orbit, "vehicle": vehicle_id,
        "rules": asdict(rules),
        "verdicts": [asdict(v) for v in verdicts],
        "provenance": collect_provenance("sweep", 0),
    }
    (out_dir / "verdicts.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")
    (out_dir / "iip_traces_published.geojson").write_text(
        json.dumps({"type": "FeatureCollection",
                    "features": [traces[k] for k in sorted(traces)]}, indent=1),
        encoding="utf-8",
    )
    payload["out_dir"] = str(out_dir)
    return payload
