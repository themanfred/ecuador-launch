"""Result persistence: frozen experiment directories.

Layout per run (PRD Phase B):

    experiments/<campaign>/<run_id>/
        config.resolved.yaml
        provenance.json
        summary.json
        trajectory.parquet   (time series, SI units in column names)
        events.json
        figures/
        logs/

Existing run directories are never overwritten (accidental-overwrite
protection); a new run id must be minted instead.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from ..config import MissionConfig, config_hash, dump_resolved
from ..dynamics.propagator import Trajectory
from .provenance import collect_provenance, make_run_id


def trajectory_frame(traj: Trajectory):
    """Trajectory as a pandas DataFrame with unit-suffixed columns."""
    import pandas as pd

    return pd.DataFrame(
        {
            "t_s": traj.t,
            "x_eci_m": traj.r_eci[:, 0],
            "y_eci_m": traj.r_eci[:, 1],
            "z_eci_m": traj.r_eci[:, 2],
            "vx_eci_ms": traj.v_eci[:, 0],
            "vy_eci_ms": traj.v_eci[:, 1],
            "vz_eci_ms": traj.v_eci[:, 2],
            "lat_deg": np.rad2deg(traj.lat),
            "lon_deg": np.rad2deg(traj.lon),
            "alt_m": traj.alt,
            "v_inertial_ms": traj.v_inertial,
            "v_rel_ms": traj.v_rel,
            "mass_kg": traj.mass,
            "q_dyn_pa": traj.q_dyn,
            "mach": traj.mach,
            "gamma_rad": traj.gamma,
            "thrust_acc_ms2": np.linalg.norm(traj.a_thrust, axis=1),
            "drag_acc_ms2": np.linalg.norm(traj.a_drag, axis=1),
            "stage": traj.stage,
            "phase": traj.phase,
        }
    )


def save_run(
    mission: MissionConfig,
    traj: Trajectory,
    summary: dict,
    campaign: str = "adhoc",
    experiments_dir: str | Path = "experiments",
    run_id: str | None = None,
) -> Path:
    """Freeze one run to disk; returns the run directory.

    Raises
    ------
    FileExistsError
        If the run directory already exists (no silent overwrites).
    """
    ch = config_hash(mission)
    rid = run_id or make_run_id(mission.name, ch)
    run_dir = Path(experiments_dir) / campaign / rid
    if run_dir.exists():
        raise FileExistsError(f"run directory already exists: {run_dir}")
    (run_dir / "figures").mkdir(parents=True)
    (run_dir / "logs").mkdir()
    dump_resolved(mission, run_dir / "config.resolved.yaml")
    prov = collect_provenance(ch, mission.seed, extra={"run_id": rid, "status": traj.status})
    (run_dir / "provenance.json").write_text(json.dumps(prov, indent=1), encoding="utf-8")
    summary_full = {
        "run_id": rid,
        "status": traj.status,
        "site": mission.site.id,
        "vehicle": mission.vehicle.name,
        "mission": mission.name,
        "seed": mission.seed,
        **summary,
        "provenance": prov,
    }
    (run_dir / "summary.json").write_text(
        json.dumps(summary_full, indent=1, default=_json_default), encoding="utf-8"
    )
    (run_dir / "events.json").write_text(
        json.dumps({k: float(v) for k, v in traj.events.items()}, indent=1), encoding="utf-8"
    )
    try:
        trajectory_frame(traj).to_parquet(run_dir / "trajectory.parquet", index=False)
    except ImportError:  # pandas/pyarrow optional: fall back to npz, note it
        np.savez_compressed(run_dir / "trajectory.npz", t=traj.t, r_eci=traj.r_eci,
                            v_eci=traj.v_eci, mass=traj.mass, alt=traj.alt)
        (run_dir / "logs" / "io_warning.txt").write_text(
            "pandas/pyarrow unavailable; trajectory stored as npz", encoding="utf-8"
        )
    return run_dir


def _json_default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(f"not JSON serializable: {type(o)}")


def load_summary(run_dir: str | Path) -> dict:
    """Read a frozen run summary."""
    return json.loads((Path(run_dir) / "summary.json").read_text(encoding="utf-8"))
