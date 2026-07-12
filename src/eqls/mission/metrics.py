"""Delta-v budget decomposition and scalar mission metrics.

Mathematical definitions (all integrals over the powered + coast ascent,
trapezoidal quadrature on the recorded time series; v-hat is the unit
*inertial* velocity):

- propulsive        dv_prop  = int T/m dt
- gravity loss      L_grav   = -int (a_grav . v_hat) dt
- aerodynamic loss  L_drag   = -int (a_drag . v_hat) dt
- steering loss     L_steer  = int (T/m) (1 - u_hat . v_hat) dt
- rotational contribution    = |v_inertial(t=0)| (pad velocity from Earth
  rotation; its projection on the launch azimuth is reported separately)

Closure identity (exact in the continuum, so the residual measures
numerical/sampling error, not physics):

    |v_f| - |v_0| = dv_prop - L_grav - L_drag - L_steer + residual

No term is double-counted: each is the projection of one acceleration
term of the equations of motion onto the instantaneous velocity
direction, and d|v|/dt equals the sum of those projections.
"""

from __future__ import annotations

import numpy as np

from ..constants import OMEGA_EARTH, R_EARTH_EQ
from ..dynamics.propagator import Trajectory


def delta_v_budget(traj: Trajectory, site_latitude: float, azimuth: float) -> dict:
    """Compute the decomposed Delta-v budget from a flown trajectory.

    Parameters
    ----------
    traj : Trajectory
    site_latitude : float
        Geodetic latitude of the launch site [rad] (for the analytic
        rotational-contribution reference).
    azimuth : float
        Launch azimuth [rad].

    Returns
    -------
    dict
        Budget terms [m/s] plus the closure residual.
    """
    t = traj.t
    n = len(t)
    if n < 3:
        return {"error": "trajectory too short"}
    v = traj.v_eci
    vmag = traj.v_inertial
    vhat = np.where(vmag[:, None] > 1e-9, v / np.maximum(vmag, 1e-9)[:, None], 0.0)
    a_thr_mag = np.linalg.norm(traj.a_thrust, axis=1)
    thr_along = np.einsum("ij,ij->i", traj.a_thrust, vhat)
    dv_prop = float(np.trapezoid(a_thr_mag, t))
    grav_loss = float(-np.trapezoid(np.einsum("ij,ij->i", traj.a_gravity, vhat), t))
    drag_loss = float(-np.trapezoid(np.einsum("ij,ij->i", traj.a_drag, vhat), t))
    steer_loss = float(np.trapezoid(a_thr_mag - thr_along, t))
    v0, vf = float(vmag[0]), float(vmag[-1])
    residual = (vf - v0) - (dv_prop - grav_loss - drag_loss - steer_loss)
    rot_analytic = OMEGA_EARTH * R_EARTH_EQ * np.cos(site_latitude)
    return {
        "propulsive_dv_ms": dv_prop,
        "gravity_loss_ms": grav_loss,
        "aero_loss_ms": drag_loss,
        "steering_loss_ms": steer_loss,
        "rotational_contribution_pad_ms": v0,
        "rotational_contribution_analytic_ms": float(rot_analytic),
        "rotational_projection_on_azimuth_ms": float(rot_analytic * np.sin(azimuth)),
        "inertial_velocity_final_ms": vf,
        "closure_residual_ms": float(residual),
        "definition": "see eqls.mission.metrics docstring",
    }


def summary_metrics(traj: Trajectory) -> dict:
    """Scalar flight metrics with units in key names."""
    if len(traj.t) == 0:
        return {"status": traj.status}
    i_maxq = int(np.argmax(traj.q_dyn))
    out = {
        "status": traj.status,
        "flight_time_s": float(traj.t[-1]),
        "max_altitude_km": float(np.max(traj.alt) / 1000.0),
        "max_q_pa": float(traj.q_dyn[i_maxq]),
        "max_q_time_s": float(traj.t[i_maxq]),
        "max_q_altitude_km": float(traj.alt[i_maxq] / 1000.0),
        "final_mass_kg": float(traj.mass[-1]),
        "final_velocity_inertial_ms": float(traj.v_inertial[-1]),
        "events_s": {k: float(v) for k, v in traj.events.items()},
        "notes": traj.notes,
    }
    return out
