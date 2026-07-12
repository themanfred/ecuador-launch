"""Coordinate frames and transformations for EQLS.

Frames
------
ECI : pseudo-inertial, Earth-centered. z along rotation axis, x aligned
    with the ECEF x-axis at simulation epoch t=0 (i.e. we set the Earth
    rotation angle theta(0) = 0). This is a documented simplified sidereal
    model [ASSUMPTION]: absolute RAAN values are therefore relative to the
    launch epoch, which is sufficient for ascent trade studies where only
    relative geometry (site, azimuth, ground track) matters.
ECEF : Earth-centered Earth-fixed, WGS-84.
Geodetic : latitude/longitude on WGS-84 ellipsoid, altitude above it.
ENU : local East-North-Up at a geodetic point (for azimuth/elevation).

All functions use SI units and radians. NumPy docstring style.
"""

from __future__ import annotations

import numpy as np

from .constants import ECC2_EARTH, OMEGA_EARTH, R_EARTH_EQ

_OMEGA_VEC = np.array([0.0, 0.0, OMEGA_EARTH])


def earth_rotation_angle(t: float, theta0: float = 0.0) -> float:
    """Earth rotation angle at simulation time t.

    Parameters
    ----------
    t : float
        Seconds since simulation epoch.
    theta0 : float
        Rotation angle at epoch [rad]. Default 0 (see module docstring).

    Returns
    -------
    float
        Angle theta [rad] such that ECEF = R3(theta) @ ECI.
    """
    return theta0 + OMEGA_EARTH * t


def rot3(angle: float) -> np.ndarray:
    """Rotation matrix about the z-axis by ``angle`` [rad] (frame rotation)."""
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])


def geodetic_to_ecef(lat: float, lon: float, alt: float) -> np.ndarray:
    """Convert geodetic coordinates to ECEF position.

    Parameters
    ----------
    lat, lon : float
        Geodetic latitude and longitude [rad].
    alt : float
        Geodetic altitude above the WGS-84 ellipsoid [m].

    Returns
    -------
    ndarray, shape (3,)
        ECEF position [m].
    """
    sin_lat, cos_lat = np.sin(lat), np.cos(lat)
    n = R_EARTH_EQ / np.sqrt(1.0 - ECC2_EARTH * sin_lat**2)
    x = (n + alt) * cos_lat * np.cos(lon)
    y = (n + alt) * cos_lat * np.sin(lon)
    z = (n * (1.0 - ECC2_EARTH) + alt) * sin_lat
    return np.array([x, y, z])


def ecef_to_geodetic(r_ecef: np.ndarray, tol: float = 1e-12, max_iter: int = 25) -> tuple[float, float, float]:
    """Convert ECEF position to geodetic coordinates (iterative).

    Parameters
    ----------
    r_ecef : ndarray, shape (3,)
        ECEF position [m].

    Returns
    -------
    lat, lon, alt : float
        Geodetic latitude [rad], longitude [rad], altitude [m].

    Notes
    -----
    Standard fixed-point iteration on the geodetic latitude (Vallado
    Algorithm 12); converges to <1e-12 rad in a handful of iterations
    for all launch-relevant altitudes.
    """
    x, y, z = float(r_ecef[0]), float(r_ecef[1]), float(r_ecef[2])
    lon = np.arctan2(y, x)
    p = np.hypot(x, y)
    if p < 1e-9:  # polar axis
        lat = np.sign(z) * np.pi / 2
        n = R_EARTH_EQ / np.sqrt(1.0 - ECC2_EARTH)
        return lat, lon, abs(z) - n * (1.0 - ECC2_EARTH)
    lat = np.arctan2(z, p * (1.0 - ECC2_EARTH))
    for _ in range(max_iter):
        sin_lat = np.sin(lat)
        n = R_EARTH_EQ / np.sqrt(1.0 - ECC2_EARTH * sin_lat**2)
        alt = p / np.cos(lat) - n
        lat_new = np.arctan2(z, p * (1.0 - ECC2_EARTH * n / (n + alt)))
        if abs(lat_new - lat) < tol:
            lat = lat_new
            break
        lat = lat_new
    sin_lat = np.sin(lat)
    # well-conditioned altitude at all latitudes:
    # h = p cos(lat) + z sin(lat) - a sqrt(1 - e^2 sin^2(lat))
    alt = (
        p * np.cos(lat)
        + z * sin_lat
        - R_EARTH_EQ * np.sqrt(1.0 - ECC2_EARTH * sin_lat**2)
    )
    return float(lat), float(lon), float(alt)


def eci_to_ecef(r_eci: np.ndarray, v_eci: np.ndarray | None, t: float, theta0: float = 0.0) -> tuple[np.ndarray, np.ndarray | None]:
    """Rotate ECI state into ECEF at time t.

    Velocity transformation subtracts the frame-rotation term:
    ``v_ecef = R3(theta) @ (v_eci - omega x r_eci)``.
    """
    rot = rot3(earth_rotation_angle(t, theta0))
    r_ecef = rot @ r_eci
    v_ecef = None if v_eci is None else rot @ (v_eci - np.cross(_OMEGA_VEC, r_eci))
    return r_ecef, v_ecef


def ecef_to_eci(r_ecef: np.ndarray, v_ecef: np.ndarray | None, t: float, theta0: float = 0.0) -> tuple[np.ndarray, np.ndarray | None]:
    """Rotate ECEF state into ECI at time t (inverse of :func:`eci_to_ecef`)."""
    rot = rot3(earth_rotation_angle(t, theta0)).T
    r_eci = rot @ r_ecef
    v_eci = None if v_ecef is None else rot @ v_ecef + np.cross(_OMEGA_VEC, r_eci)
    return r_eci, v_eci


def enu_basis(lat: float, lon: float) -> np.ndarray:
    """Local East-North-Up unit vectors at a geodetic point, in ECEF axes.

    Returns
    -------
    ndarray, shape (3, 3)
        Rows are the east, north, up unit vectors.
    """
    sla, cla = np.sin(lat), np.cos(lat)
    slo, clo = np.sin(lon), np.cos(lon)
    east = np.array([-slo, clo, 0.0])
    north = np.array([-sla * clo, -sla * slo, cla])
    up = np.array([cla * clo, cla * slo, sla])
    return np.vstack([east, north, up])


def launch_site_state_eci(lat: float, lon: float, alt: float) -> tuple[np.ndarray, np.ndarray]:
    """Initial ECI state of a launch pad at epoch t=0.

    The pad is fixed to the rotating Earth, so its inertial velocity is
    ``omega x r`` — this term is where the equatorial advantage lives.

    Returns
    -------
    r_eci, v_eci : ndarray
        Position [m] and inertial velocity [m/s] at t=0.
    """
    r_ecef = geodetic_to_ecef(lat, lon, alt)
    r_eci, v_eci = ecef_to_eci(r_ecef, np.zeros(3), 0.0)
    return r_eci, v_eci


def velocity_relative_to_atmosphere(r_eci: np.ndarray, v_eci: np.ndarray) -> np.ndarray:
    """Velocity relative to the co-rotating atmosphere: ``v - omega x r`` [m/s]."""
    return v_eci - np.cross(_OMEGA_VEC, r_eci)


def flight_path_angle(r: np.ndarray, v: np.ndarray) -> float:
    """Flight-path angle gamma [rad] of velocity ``v`` w.r.t. local horizontal at ``r``."""
    vn = np.linalg.norm(v)
    if vn < 1e-9:
        return np.pi / 2
    return float(np.arcsin(np.clip(np.dot(r, v) / (np.linalg.norm(r) * vn), -1.0, 1.0)))


def azimuth_of_velocity(r_ecef: np.ndarray, v_ecef: np.ndarray) -> float:
    """Ground-relative azimuth [rad, clockwise from north] of ``v_ecef`` at ``r_ecef``."""
    lat, lon, _ = ecef_to_geodetic(r_ecef)
    e, n, _u = enu_basis(lat, lon)
    return float(np.arctan2(np.dot(v_ecef, e), np.dot(v_ecef, n))) % (2 * np.pi)


def inertial_launch_azimuth(lat: float, azimuth_target: float, v_orbit: float) -> float:
    """Inertial azimuth correction for Earth rotation (spherical, first order).

    ``sin A_inertial = sin A_target - (v_eq cos lat / v_orbit) ...`` is NOT
    applied automatically; the propagator flies the *ground-relative*
    azimuth from the YAML. This helper exists for analysis notebooks.
    [E] First-order formula, Vallado sec. 6.4.
    """
    from .constants import OMEGA_EARTH, R_EARTH_EQ

    v_eq = OMEGA_EARTH * R_EARTH_EQ
    return float(np.arcsin(np.clip(np.sin(azimuth_target) + v_eq * np.cos(lat) / v_orbit, -1, 1)))
