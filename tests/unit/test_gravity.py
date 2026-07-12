"""Unit tests: point-mass + J2 gravity."""

import numpy as np

from eqls.constants import J2_EARTH, MU_EARTH, R_EARTH_EQ
from eqls.dynamics.gravity import gravity_j2, gravity_point_mass, gravity_total


def test_point_mass_surface_magnitude():
    a = gravity_point_mass(np.array([R_EARTH_EQ, 0.0, 0.0]))
    assert abs(np.linalg.norm(a) - MU_EARTH / R_EARTH_EQ**2) < 1e-12
    assert abs(np.linalg.norm(a) - 9.798) < 0.005  # known value at equator radius


def test_point_mass_direction():
    r = np.array([1e7, 2e6, -3e6])
    a = gravity_point_mass(r)
    assert np.allclose(np.cross(a, r), 0.0, atol=1e-4)
    assert np.dot(a, r) < 0.0


def test_j2_reference_magnitude_equator():
    """At the equator on the x-axis: a_J2 = -3/2 J2 (mu/r^2) (Re/r)^2 * (-x_hat)."""
    r = np.array([R_EARTH_EQ, 0.0, 0.0])
    a = gravity_j2(r)
    expected = -1.5 * J2_EARTH * MU_EARTH / R_EARTH_EQ**2
    assert abs(a[0] - expected) / abs(expected) < 1e-12
    assert a[1] == 0.0 and a[2] == 0.0


def test_j2_reference_magnitude_pole():
    """On the polar axis the z-factor is (3 - 5) = -2 -> +3 J2 mu Re^2 / r^4."""
    r = np.array([0.0, 0.0, R_EARTH_EQ])
    a = gravity_j2(r)
    expected = 3.0 * J2_EARTH * MU_EARTH / R_EARTH_EQ**2
    assert abs(a[2] - expected) / abs(expected) < 1e-12


def test_j2_small_relative_to_point_mass():
    r = np.array([R_EARTH_EQ + 5e5, 0.0, 0.0])
    ratio = np.linalg.norm(gravity_j2(r)) / np.linalg.norm(gravity_point_mass(r))
    assert 1e-4 < ratio < 2e-3  # order J2


def test_total_toggle():
    r = np.array([R_EARTH_EQ + 5e5, 1e5, 2e5])
    assert np.allclose(
        gravity_total(r, include_j2=False), gravity_point_mass(r), atol=0
    )
    assert not np.allclose(gravity_total(r, include_j2=True), gravity_point_mass(r))
