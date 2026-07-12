"""Open-loop parametric guidance (thrust-direction law) for EQLS.

Strictly 3-DOF: this module returns a thrust *direction* unit vector; no
attitude dynamics, no closed-loop control. Phases [ASSUMPTION]:

1. ``vertical``      : thrust along local geodetic up.
2. ``pitch_kick``    : linear tilt from up toward the launch azimuth,
                       reaching ``pitch_kick`` rad after ``kick_duration``.
3. ``gravity_turn``  : thrust aligned with atmosphere-relative velocity
                       (zero angle of attack -> gravity curves the path).
4. ``linear_pitch``  : upper stage; commanded pitch above local horizontal
                       decreases linearly across the burn, in the plane of
                       the inertial velocity.
"""

from __future__ import annotations

import numpy as np

from ..coordinates import (
    earth_rotation_angle,
    ecef_to_geodetic,
    enu_basis,
    rot3,
    velocity_relative_to_atmosphere,
)


def _local_frame_eci(r_eci: np.ndarray, t: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """East, north, up unit vectors at the sub-vehicle point, in ECI axes."""
    rot = rot3(earth_rotation_angle(t))
    r_ecef = rot @ r_eci
    lat, lon, _ = ecef_to_geodetic(r_ecef)
    enu_ecef = enu_basis(lat, lon)
    return tuple(rot.T @ enu_ecef[i] for i in range(3))  # type: ignore[return-value]


def azimuth_direction_eci(r_eci: np.ndarray, t: float, azimuth: float) -> np.ndarray:
    """Horizontal unit vector at ``r_eci`` pointing along ground azimuth [rad]."""
    east, north, _ = _local_frame_eci(r_eci, t)
    return np.sin(azimuth) * east + np.cos(azimuth) * north


def thrust_direction_vertical(r_eci: np.ndarray, t: float) -> np.ndarray:
    """Phase 1: local geodetic up."""
    _, _, up = _local_frame_eci(r_eci, t)
    return up


def thrust_direction_pitch_kick(
    r_eci: np.ndarray, t: float, t_kick_start: float, kick_duration: float,
    pitch_kick: float, azimuth: float,
) -> np.ndarray:
    """Phase 2: tilt from up toward the azimuth by a linearly growing angle."""
    frac = np.clip((t - t_kick_start) / kick_duration, 0.0, 1.0)
    delta = frac * pitch_kick
    _, _, up = _local_frame_eci(r_eci, t)
    horiz = azimuth_direction_eci(r_eci, t, azimuth)
    u = np.cos(delta) * up + np.sin(delta) * horiz
    return u / np.linalg.norm(u)


def thrust_direction_gravity_turn(r_eci: np.ndarray, v_eci: np.ndarray) -> np.ndarray:
    """Phase 3: unit vector along atmosphere-relative velocity."""
    v_rel = velocity_relative_to_atmosphere(r_eci, v_eci)
    n = np.linalg.norm(v_rel)
    if n < 1.0:  # degenerate (should not occur mid-turn); fall back to radial
        return r_eci / np.linalg.norm(r_eci)
    return v_rel / n


def thrust_direction_linear_pitch(
    r_eci: np.ndarray, v_eci: np.ndarray, t: float,
    burn_fraction: float, pitch0: float, pitch1: float, azimuth: float,
) -> np.ndarray:
    """Phase 4: commanded pitch above local horizontal, linear in burn fraction.

    The horizontal component follows the projection of the inertial
    velocity onto the local horizontal plane (keeps the trajectory plane);
    if that projection is degenerate the launch azimuth is used.
    """
    pitch = pitch0 + (pitch1 - pitch0) * np.clip(burn_fraction, 0.0, 1.0)
    _, _, up = _local_frame_eci(r_eci, t)
    v_h = v_eci - np.dot(v_eci, up) * up
    n = np.linalg.norm(v_h)
    horiz = v_h / n if n > 1.0 else azimuth_direction_eci(r_eci, t, azimuth)
    u = np.cos(pitch) * horiz + np.sin(pitch) * up
    return u / np.linalg.norm(u)
