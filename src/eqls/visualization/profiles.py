"""Time-history profile figures (altitude, velocity, mass, q, budget)."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from ..dynamics.propagator import Trajectory

_NOTE = "3-DOF feasibility simulation — EQLS"


def plot_profiles(
    traj: Trajectory, out_path: str | Path, title: str = "", repro_command: str = ""
) -> Path:
    """2x3 panel: altitude, velocity, mass, dynamic pressure, acceleration, Mach."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = traj.t
    fig, axes = plt.subplots(2, 3, figsize=(13, 7), sharex=True)
    panels = [
        (traj.alt / 1e3, "Altitude [km]"),
        (traj.v_inertial, "Inertial velocity [m/s]"),
        (traj.mass, "Mass [kg]"),
        (traj.q_dyn / 1e3, "Dynamic pressure [kPa]"),
        (np.linalg.norm(traj.a_thrust, axis=1) / 9.80665, "Thrust accel [g]"),
        (traj.mach, "Mach [-]"),
    ]
    for ax, (ydata, lab) in zip(axes.ravel(), panels):
        ax.plot(t, ydata, lw=1.2)
        ax.set_ylabel(lab)
        ax.grid(alpha=0.3)
        for ev in ("max_q", "meco", "stage2_ignition", "seco", "karman"):
            if ev in traj.events:
                ax.axvline(traj.events[ev], color="#cc6666", lw=0.6, alpha=0.6)
    for ax in axes[1]:
        ax.set_xlabel("Time [s]")
    fig.suptitle(title or "Flight profiles")
    fig.text(0.01, 0.005, _NOTE + (f" | reproduce: {repro_command}" if repro_command else ""),
             fontsize=7, color="#555555")
    fig.tight_layout()
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def plot_dv_budget(budget: dict, out_path: str | Path, title: str = "Delta-v budget") -> Path:
    """Stacked-bar Delta-v decomposition for one or more scenarios."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = ["gravity_loss_ms", "aero_loss_ms", "steering_loss_ms"]
    fig, ax = plt.subplots(figsize=(6, 5))
    base = 0.0
    colors = {"gravity_loss_ms": "#4477aa", "aero_loss_ms": "#ee6677",
              "steering_loss_ms": "#ccbb44"}
    ax.bar(0, budget["inertial_velocity_final_ms"], color="#228833",
           label=f"Final inertial v ({budget['inertial_velocity_final_ms']:.0f} m/s)")
    base = budget["inertial_velocity_final_ms"]
    for k in labels:
        ax.bar(0, budget[k], bottom=base, color=colors[k],
               label=f"{k.replace('_ms','').replace('_',' ')} ({budget[k]:.0f} m/s)")
        base += budget[k]
    ax.bar(1, budget["rotational_contribution_pad_ms"], color="#66ccee",
           label=f"Earth rotation at pad ({budget['rotational_contribution_pad_ms']:.0f} m/s)")
    ax.bar(1, budget["propulsive_dv_ms"], bottom=budget["rotational_contribution_pad_ms"],
           color="#aa3377", label=f"Propulsive dv ({budget['propulsive_dv_ms']:.0f} m/s)")
    ax.set_xticks([0, 1], ["Required (v + losses)", "Supplied (rotation + propulsion)"])
    ax.set_ylabel("Delta-v [m/s]")
    ax.set_title(title + f"\nclosure residual {budget['closure_residual_ms']:.1f} m/s")
    ax.legend(fontsize=8)
    fig.text(0.01, 0.005, _NOTE, fontsize=7, color="#555555")
    fig.tight_layout()
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out
