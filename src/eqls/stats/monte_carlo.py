"""Monte Carlo dispersion campaigns (LHS + joblib).

Each sample perturbs the vehicle (Isp, thrust, dry mass), environment
(density, equivalent wind) and initial guidance (azimuth/pitch error),
re-flies the ascent, and records scalar outcomes plus the stage-1
ballistic drop point. Failed samples are logged, never dropped silently.

Individual sample impact points stay INTERNAL (memory / non-published
experiment artifacts); only aggregated ellipses are exported by the io
layer (dual-use rule RNF3).
"""

from __future__ import annotations

from dataclasses import asdict

import numpy as np
from joblib import Parallel, delayed

from ..config import MissionConfig
from ..corridors.iip import _ballistic_impact
from ..dynamics.atmosphere import USStandardAtmosphere1976
from ..dynamics.propagator import AscentPropagator
from ..mission.orbit_targets import rv_to_elements
from .sampling import DispersionSample, DispersionSpec, lhs_samples


def _perturbed_mission(mission: MissionConfig, s: DispersionSample) -> MissionConfig:
    m = mission.model_copy(deep=True)
    stages = []
    for st in m.vehicle.stages:
        eng = st.engine.model_copy(
            update={
                "thrust_sl": st.engine.thrust_sl * s.thrust_factor,
                "thrust_vac": st.engine.thrust_vac * s.thrust_factor,
                "isp_sl": st.engine.isp_sl * s.isp_factor,
                "isp_vac": st.engine.isp_vac * s.isp_factor,
            }
        )
        stages.append(
            st.model_copy(update={"engine": eng, "dry_mass": st.dry_mass * s.dry_mass_factor})
        )
    m.vehicle = m.vehicle.model_copy(update={"stages": stages})
    m.azimuth_deg = float((m.azimuth_deg + np.rad2deg(s.azimuth_error_rad)) % 360.0)
    m.guidance.pitch_kick_deg = max(
        m.guidance.pitch_kick_deg + np.rad2deg(s.pitch_error_rad), 0.0
    )
    m.simulation.density_scale = s.density_factor
    m.simulation.wind_east_ms = s.wind_east_ms
    m.simulation.wind_north_ms = s.wind_north_ms
    return m


def run_sample(
    mission: MissionConfig,
    sample: DispersionSample,
    index: int,
    fast: bool = True,
    stage1_only: bool = False,
) -> dict:
    """Fly one perturbed sample; returns a flat result record.

    ``stage1_only`` stops at stage separation (corridor drop-zone MC;
    ~3x faster, no insertion metrics).
    """
    m = _perturbed_mission(mission, sample)
    if fast:
        # dispersion sigma >> integrator error at these tolerances; the
        # stage1-only path relaxes further (drop-zone statistics only)
        m.simulation.rtol = 1e-6 if stage1_only else 1e-7
        m.simulation.atol = m.simulation.rtol
        m.simulation.sample_dt_s = 20.0 if stage1_only else 5.0
    rec: dict = {"index": index, **asdict(sample)}
    try:
        traj = AscentPropagator(m).fly(stop_after_separation=stage1_only)
    except Exception as exc:  # noqa: BLE001 - failure must be recorded, not raised
        rec.update(status="error", error=str(exc))
        return rec
    rec["status"] = traj.status
    rec["max_altitude_km"] = float(np.max(traj.alt) / 1e3) if len(traj.t) else np.nan
    # stage-1 drop point: ballistic from the separation state
    if "stage_separation" in traj.events:
        i = int(np.searchsorted(traj.t, traj.events["stage_separation"]))
        i = min(i, len(traj.t) - 1)
        atmo = USStandardAtmosphere1976(m.simulation.upper_atmosphere)
        res = _ballistic_impact(
            traj.r_eci[i], traj.v_eci[i], m.vehicle.stages[0].dry_mass,
            float(traj.t[i]), m.vehicle.drag, atmo,
        )
        if res is not None:
            rec["stage1_drop_lat_deg"] = float(np.rad2deg(res[0]))
            rec["stage1_drop_lon_deg"] = float(np.rad2deg(res[1]))
    ins = traj.insertion_state
    if ins is not None:
        el = rv_to_elements(ins[0], ins[1])
        rec.update(
            t_seco_s=float(ins[2]),
            v_insertion_ms=float(np.linalg.norm(ins[1])),
            perigee_alt_km=el.perigee_altitude / 1e3,
            apogee_alt_km=el.apogee_altitude / 1e3,
            inclination_deg=float(np.rad2deg(el.inc)),
        )
    return rec


def run_campaign(
    mission: MissionConfig,
    n_samples: int,
    spec: DispersionSpec | None = None,
    seed: int | None = None,
    n_jobs: int = -1,
    fast: bool = True,
    stage1_only: bool = False,
) -> list[dict]:
    """Run an LHS Monte Carlo campaign (embarrassingly parallel).

    Returns one record per sample; records with ``status='error'`` are
    kept for the failure log. Deterministic in ``seed``.
    """
    spec = spec or DispersionSpec()
    seed = mission.seed if seed is None else seed
    samples = lhs_samples(spec, n_samples, seed)
    results = Parallel(n_jobs=n_jobs, prefer="processes")(
        delayed(run_sample)(mission, s, i, fast, stage1_only) for i, s in enumerate(samples)
    )
    return list(results)
