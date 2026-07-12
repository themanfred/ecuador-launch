"""Modular accelerations for the 3-DOF equations of motion.

``a_total = a_gravity + a_J2 + a_drag + a_thrust`` — each term lives in
its own function so ablation campaigns (C5) can switch them off.
All SI, ECI frame.
"""

from __future__ import annotations

import numpy as np

from ..coordinates import ecef_to_geodetic, eci_to_ecef, velocity_relative_to_atmosphere
from .atmosphere import AtmosphereState, USStandardAtmosphere1976


def geodetic_altitude(r_eci: np.ndarray, t: float) -> float:
    """Geodetic altitude [m] of an ECI position at time t."""
    r_ecef, _ = eci_to_ecef(r_eci, None, t)
    _, _, alt = ecef_to_geodetic(r_ecef)
    return alt


def drag_acceleration(
    r_eci: np.ndarray,
    v_eci: np.ndarray,
    mass: float,
    atmo_state: AtmosphereState,
    cd: float,
    area: float,
    rotating_atmosphere: bool = True,
    wind_eci: np.ndarray | None = None,
) -> np.ndarray:
    """Aerodynamic drag acceleration [m/s^2].

    Drag opposes the velocity relative to the (co-rotating) atmosphere:
    ``a_D = -0.5 rho |v_rel| v_rel Cd A / m``. ``wind_eci`` is an optional
    steady equivalent wind [m/s] added to the air mass motion
    (Monte Carlo dispersion [ASSUMPTION], not a deterministic profile).
    """
    if atmo_state.density <= 0.0:
        return np.zeros(3)
    v_rel = (
        velocity_relative_to_atmosphere(r_eci, v_eci) if rotating_atmosphere else v_eci
    )
    if wind_eci is not None:
        v_rel = v_rel - wind_eci
    vn = np.linalg.norm(v_rel)
    if vn < 1e-9:
        return np.zeros(3)
    return -0.5 * atmo_state.density * vn * v_rel * cd * area / mass


def mach_number(r_eci: np.ndarray, v_eci: np.ndarray, atmo_state: AtmosphereState) -> float:
    """Mach number [-] based on atmosphere-relative speed."""
    if atmo_state.speed_of_sound <= 0:
        return 0.0
    v_rel = velocity_relative_to_atmosphere(r_eci, v_eci)
    return float(np.linalg.norm(v_rel) / atmo_state.speed_of_sound)


def dynamic_pressure(r_eci: np.ndarray, v_eci: np.ndarray, atmo_state: AtmosphereState) -> float:
    """Dynamic pressure q = 0.5 rho v_rel^2 [Pa]."""
    v_rel = velocity_relative_to_atmosphere(r_eci, v_eci)
    return float(0.5 * atmo_state.density * np.dot(v_rel, v_rel))
