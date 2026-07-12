"""3-D trajectory visualization around the Earth.

Two backends: matplotlib (static, reproducible, headless-safe) and
plotly (interactive HTML). Purely presentational — never modifies
physics. Every figure carries the visible note "3-DOF feasibility
simulation" (disambiguation rule: this is not a digital twin).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from ..constants import KARMAN_ALTITUDE, R_EARTH_EQ
from ..dynamics.propagator import Trajectory

_NOTE = "3-DOF feasibility simulation — EQLS"

_EVENT_LABELS = {
    "liftoff": "Liftoff",
    "max_q": "Max-Q",
    "stage_separation": "Stage sep",
    "karman": "Karman 100 km",
    "seco": "SECO",
    "insertion": "Insertion",
    "fairing_jettison": "Fairing",
}


def _earth_wireframe(ax, n: int = 36) -> None:
    u = np.linspace(0, 2 * np.pi, n)
    v = np.linspace(-np.pi / 2, np.pi / 2, n // 2)
    R = R_EARTH_EQ / 1e6
    x = R * np.outer(np.cos(u), np.cos(v))
    y = R * np.outer(np.sin(u), np.cos(v))
    z = R * np.outer(np.ones_like(u), np.sin(v))
    ax.plot_wireframe(x, y, z, color="#9db4c8", linewidth=0.3, alpha=0.6)
    th = np.linspace(0, 2 * np.pi, 181)
    ax.plot(R * np.cos(th), R * np.sin(th), 0 * th, color="#4477aa", lw=1.0, label="Equator")
    ax.plot([0, 0], [0, 0], [-1.3 * R, 1.3 * R], color="#666666", lw=0.8, ls="--")


def _event_index(traj: Trajectory, t_ev: float) -> int:
    return int(np.clip(np.searchsorted(traj.t, t_ev), 0, len(traj.t) - 1))


def plot_trajectory_3d_matplotlib(
    trajs: list[tuple[str, Trajectory]],
    out_path: str | Path,
    target_altitude_m: float | None = None,
    title: str = "Ascent trajectory",
    repro_command: str = "",
) -> Path:
    """Static 3-D figure (PNG/SVG by extension). Multiple labeled trajectories."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(9, 8))
    ax = fig.add_subplot(111, projection="3d")
    _earth_wireframe(ax)
    colors = plt.cm.tab10.colors
    for k, (label, traj) in enumerate(trajs):
        r = traj.r_eci / 1e6
        stages = np.asarray(traj.stage)
        for si, style in [(0, "-"), (1, "-"), (-1, ":")]:
            mask = stages == si
            if mask.any():
                ax.plot(r[mask, 0], r[mask, 1], r[mask, 2], style,
                        color=colors[k % 10], lw=1.6,
                        label=f"{label} (stage {si})" if si >= 0 else None)
        for ev, txt in _EVENT_LABELS.items():
            if ev in traj.events:
                i = _event_index(traj, traj.events[ev])
                ax.scatter(*r[i], s=18, color=colors[k % 10])
                ax.text(*r[i], f" {txt}", fontsize=7)
    if target_altitude_m is not None:
        Rt = (R_EARTH_EQ + target_altitude_m) / 1e6
        th = np.linspace(0, 2 * np.pi, 181)
        ax.plot(Rt * np.cos(th), Rt * np.sin(th), 0 * th, "--", color="#33aa66",
                lw=0.9, label="Target orbit (equatorial proj.)")
    ax.set_xlabel("ECI x [1000 km]")
    ax.set_ylabel("ECI y [1000 km]")
    ax.set_zlabel("ECI z [1000 km]")
    ax.set_title(title)
    ax.legend(loc="upper left", fontsize=7)
    ax.set_box_aspect((1, 1, 1))
    lim = 1.15 * (R_EARTH_EQ + (target_altitude_m or KARMAN_ALTITUDE)) / 1e6
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-lim, lim)
    foot = _NOTE + (f" | reproduce: {repro_command}" if repro_command else "")
    fig.text(0.01, 0.01, foot, fontsize=7, color="#555555")
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return out


def plot_trajectory_3d_plotly(
    trajs: list[tuple[str, Trajectory]],
    out_html: str | Path,
    title: str = "Ascent trajectory (interactive)",
) -> Path:
    """Interactive HTML (plotly). Optional dependency."""
    import plotly.graph_objects as go

    fig = go.Figure()
    u = np.linspace(0, 2 * np.pi, 60)
    v = np.linspace(-np.pi / 2, np.pi / 2, 30)
    R = R_EARTH_EQ / 1e6
    uu, vv = np.meshgrid(u, v)
    fig.add_surface(
        x=R * np.cos(uu) * np.cos(vv), y=R * np.sin(uu) * np.cos(vv), z=R * np.sin(vv),
        opacity=0.35, showscale=False, colorscale="Blues",
    )
    for label, traj in trajs:
        r = traj.r_eci / 1e6
        fig.add_scatter3d(x=r[:, 0], y=r[:, 1], z=r[:, 2], mode="lines",
                          name=label, line={"width": 4})
        for ev, txt in _EVENT_LABELS.items():
            if ev in traj.events:
                i = _event_index(traj, traj.events[ev])
                fig.add_scatter3d(x=[r[i, 0]], y=[r[i, 1]], z=[r[i, 2]], mode="markers+text",
                                  text=[txt], textfont={"size": 9}, showlegend=False,
                                  marker={"size": 4})
    fig.update_layout(
        title=f"{title}<br><sub>{_NOTE}</sub>",
        scene={"aspectmode": "data"},
        margin={"l": 0, "r": 0, "t": 60, "b": 0},
    )
    out = Path(out_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(out, include_plotlyjs="cdn")
    return out
