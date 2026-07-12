"""Unit tests: coordinate transforms and rotating-Earth kinematics."""

import numpy as np
import pytest

from eqls.constants import OMEGA_EARTH, R_EARTH_EQ, R_EARTH_POL
from eqls.coordinates import (
    ecef_to_eci,
    ecef_to_geodetic,
    eci_to_ecef,
    enu_basis,
    geodetic_to_ecef,
    launch_site_state_eci,
    velocity_relative_to_atmosphere,
)


@pytest.mark.parametrize(
    "lat_deg,lon_deg,alt",
    [(0.0, 0.0, 0.0), (-2.2, -80.9, 30.0), (28.573, -80.649, 3.0),
     (34.632, -120.611, 100.0), (89.9, 10.0, 1000.0), (-45.0, 179.9, 500000.0)],
)
def test_geodetic_ecef_roundtrip(lat_deg, lon_deg, alt):
    lat, lon = np.deg2rad(lat_deg), np.deg2rad(lon_deg)
    r = geodetic_to_ecef(lat, lon, alt)
    lat2, lon2, alt2 = ecef_to_geodetic(r)
    assert abs(lat2 - lat) < 1e-11
    assert abs(lon2 - lon) < 1e-11
    assert abs(alt2 - alt) < 1e-6


def test_ecef_equator_radius():
    r = geodetic_to_ecef(0.0, 0.0, 0.0)
    assert np.allclose(r, [R_EARTH_EQ, 0, 0])


def test_ecef_pole_radius():
    r = geodetic_to_ecef(np.pi / 2, 0.0, 0.0)
    assert abs(r[2] - R_EARTH_POL) < 1e-6


def test_eci_ecef_roundtrip_with_velocity():
    r_eci = np.array([R_EARTH_EQ + 5e5, 1e5, -2e5])
    v_eci = np.array([100.0, 7600.0, 30.0])
    t = 1234.5
    r_ecef, v_ecef = eci_to_ecef(r_eci, v_eci, t)
    r2, v2 = ecef_to_eci(r_ecef, v_ecef, t)
    assert np.allclose(r2, r_eci, atol=1e-6)
    assert np.allclose(v2, v_eci, atol=1e-9)


def test_pad_inertial_speed_at_equator():
    """At the equator the pad moves at ~465.1 m/s east (the famous number)."""
    _, v = launch_site_state_eci(0.0, 0.0, 0.0)
    assert abs(np.linalg.norm(v) - OMEGA_EARTH * R_EARTH_EQ) < 1e-9
    assert abs(np.linalg.norm(v) - 465.1) < 0.1


def test_rotation_advantage_decreases_with_latitude():
    """Physical property: |v_pad| ~ cos(latitude)."""
    speeds = []
    for lat_deg in (0.0, 15.0, 30.0, 45.0, 60.0, 85.0):
        _, v = launch_site_state_eci(np.deg2rad(lat_deg), 0.0, 0.0)
        speeds.append(np.linalg.norm(v))
    assert all(a > b for a, b in zip(speeds, speeds[1:]))
    assert abs(speeds[2] / speeds[0] - np.cos(np.deg2rad(30))) < 0.005  # geodetic vs geocentric


def test_pad_velocity_relative_to_atmosphere_is_zero():
    """A fixed pad has zero velocity in the co-rotating atmosphere."""
    r, v = launch_site_state_eci(np.deg2rad(-2.2), np.deg2rad(-80.9), 30.0)
    assert np.linalg.norm(velocity_relative_to_atmosphere(r, v)) < 1e-9


def test_enu_basis_orthonormal():
    e = enu_basis(np.deg2rad(-2.2), np.deg2rad(-80.9))
    assert np.allclose(e @ e.T, np.eye(3), atol=1e-12)
    assert np.allclose(np.cross(e[0], e[1]), e[2], atol=1e-12)  # E x N = U
