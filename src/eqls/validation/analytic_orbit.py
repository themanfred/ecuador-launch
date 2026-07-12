"""Gate C0.1 — analytical circular orbit at 500 km.

Analytic references [D]:
    v = sqrt(mu / r)  = 7 612.6 m/s  (r = 6 878 137 m)
    T = 2 pi sqrt(r^3 / mu) = 5 677 s

The gate propagates one full period with the production integrator
settings (DOP853, rtol=atol=1e-9, two-body gravity only — the analytic
reference has no J2/drag) and requires relative errors < 1e-6 together
with energy and angular-momentum drift < 1e-6 relative.
"""

from __future__ import annotations

import time

import numpy as np
from scipy.integrate import solve_ivp

from ..constants import MU_EARTH, R_EARTH_EQ
from ..dynamics.gravity import gravity_point_mass

GATE_TOLERANCE = 1e-6
ALTITUDE = 500_000.0


def run_gate(rtol: float = 1e-9, atol: float = 1e-9) -> dict:
    """Run gate C0.1 and return the full report dict (key ``passed``)."""
    r0_mag = R_EARTH_EQ + ALTITUDE
    v_analytic = float(np.sqrt(MU_EARTH / r0_mag))
    period_analytic = float(2.0 * np.pi * np.sqrt(r0_mag**3 / MU_EARTH))

    y0 = np.array([r0_mag, 0.0, 0.0, 0.0, v_analytic, 0.0])

    def rhs(t, y):
        return np.concatenate([y[3:6], gravity_point_mass(y[0:3])])

    def energy(y):
        return 0.5 * np.dot(y[3:6], y[3:6]) - MU_EARTH / np.linalg.norm(y[0:3])

    t_start = time.perf_counter()
    sol = solve_ivp(
        rhs, (0.0, period_analytic), y0, method="DOP853", rtol=rtol, atol=atol,
        dense_output=False,
    )
    wall = time.perf_counter() - t_start
    yf = sol.y[:, -1]
    rf, vf = yf[0:3], yf[3:6]
    v_sim = float(np.linalg.norm(vf))
    # after exactly one analytic period the spacecraft must be back at start
    pos_err = float(np.linalg.norm(rf - y0[0:3]))
    e0, ef = energy(y0), energy(yf)
    h0 = np.cross(y0[0:3], y0[3:6])
    hf = np.cross(rf, vf)
    report = {
        "gate": "C0.1 analytic circular orbit 500 km",
        "velocity_analytic_ms": v_analytic,
        "velocity_simulated_ms": v_sim,
        "velocity_abs_error_ms": abs(v_sim - v_analytic),
        "velocity_rel_error": abs(v_sim - v_analytic) / v_analytic,
        "period_analytic_s": period_analytic,
        "position_return_error_m": pos_err,
        "position_return_rel_error": pos_err / r0_mag,
        "energy_drift_rel": abs(ef - e0) / abs(e0),
        "ang_momentum_drift_rel": float(np.linalg.norm(hf - h0) / np.linalg.norm(h0)),
        "wall_time_s": wall,
        "tolerance": GATE_TOLERANCE,
    }
    report["passed"] = bool(
        report["velocity_rel_error"] < GATE_TOLERANCE
        and report["position_return_rel_error"] < GATE_TOLERANCE
        and report["energy_drift_rel"] < GATE_TOLERANCE
        and report["ang_momentum_drift_rel"] < GATE_TOLERANCE
    )
    return report
