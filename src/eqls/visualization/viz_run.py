"""Regenerate figures from a frozen run directory (CLI `eqls visualize`)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from ..dynamics.propagator import Trajectory


def _find_run_dir(run_id: str, experiments_dir: Path) -> Path:
    p = Path(run_id)
    if p.is_dir():
        return p
    hits = sorted(experiments_dir.glob(f"*/{run_id}")) or sorted(
        experiments_dir.glob(f"*/*{run_id}*")
    )
    if not hits:
        raise FileNotFoundError(f"run {run_id!r} not found under {experiments_dir}")
    return hits[0]


def _load_trajectory(run_dir: Path) -> Trajectory:
    import pandas as pd

    df = pd.read_parquet(run_dir / "trajectory.parquet")
    events = json.loads((run_dir / "events.json").read_text(encoding="utf-8"))
    n = len(df)
    z3 = np.zeros((n, 3))
    return Trajectory(
        t=df["t_s"].to_numpy(),
        r_eci=df[["x_eci_m", "y_eci_m", "z_eci_m"]].to_numpy(),
        v_eci=df[["vx_eci_ms", "vy_eci_ms", "vz_eci_ms"]].to_numpy(),
        mass=df["mass_kg"].to_numpy(),
        phase=list(df["phase"]),
        stage=df["stage"].to_numpy(),
        lat=np.deg2rad(df["lat_deg"].to_numpy()),
        lon=np.deg2rad(df["lon_deg"].to_numpy()),
        alt=df["alt_m"].to_numpy(),
        v_inertial=df["v_inertial_ms"].to_numpy(),
        v_rel=df["v_rel_ms"].to_numpy(),
        q_dyn=df["q_dyn_pa"].to_numpy(),
        mach=df["mach"].to_numpy(),
        gamma=df["gamma_rad"].to_numpy(),
        a_thrust=np.column_stack([df["thrust_acc_ms2"].to_numpy(), np.zeros(n), np.zeros(n)]),
        a_drag=z3.copy(),
        a_gravity=z3.copy(),
        events=events,
        status=json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))["status"],
    )


def visualize_run(run_id: str, mode: str = "3d", experiments_dir: str | Path = "experiments") -> Path:
    """Regenerate one figure for a frozen run; returns the figure path."""
    exp = Path(experiments_dir)
    run_dir = _find_run_dir(run_id, exp)
    traj = _load_trajectory(run_dir)
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    figures = run_dir / "figures"
    figures.mkdir(exist_ok=True)
    label = summary.get("mission", run_dir.name)
    repro = f"eqls visualize {run_dir.name} --mode {mode}"
    if mode == "3d":
        from .trajectory_3d import plot_trajectory_3d_matplotlib

        alt_t = summary.get("inputs", {}).get("target_orbit", {}).get("altitude_km")
        return plot_trajectory_3d_matplotlib(
            [(label, traj)], figures / "trajectory_3d.png",
            target_altitude_m=(alt_t * 1000.0 if alt_t else None),
            title=f"{label} — 3D ascent", repro_command=repro,
        )
    if mode == "3d-html":
        from .trajectory_3d import plot_trajectory_3d_plotly

        return plot_trajectory_3d_plotly([(label, traj)], figures / "trajectory_3d.html")
    if mode == "profile":
        from .profiles import plot_profiles

        return plot_profiles(traj, figures / "profiles.png", title=label, repro_command=repro)
    if mode == "dv":
        from .profiles import plot_dv_budget

        return plot_dv_budget(
            summary["delta_v_budget"], figures / "dv_budget.png", title=f"{label} delta-v budget"
        )
    raise FileNotFoundError(f"unknown mode {mode!r}: use 3d | 3d-html | profile | dv")
