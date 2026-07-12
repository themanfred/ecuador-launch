"""Unit tests: orbital elements and outcome classification."""

import numpy as np
import pytest

from eqls.config import OrbitTargetConfig
from eqls.constants import MU_EARTH, R_EARTH_EQ
from eqls.mission.orbit_targets import classify_outcome, rv_to_elements


def circular_state(alt: float, inc_deg: float):
    r = R_EARTH_EQ + alt
    v = np.sqrt(MU_EARTH / r)
    inc = np.deg2rad(inc_deg)
    return np.array([r, 0, 0]), np.array([0, v * np.cos(inc), v * np.sin(inc)])


def test_circular_equatorial_elements():
    r, v = circular_state(500e3, 0.0)
    el = rv_to_elements(r, v)
    assert abs(el.sma - (R_EARTH_EQ + 500e3)) < 1e-3
    assert el.ecc < 1e-12
    assert abs(el.inc) < 1e-12
    assert abs(el.period - 5676.978) < 0.01


def test_inclined_orbit_inclination():
    r, v = circular_state(500e3, 51.6)
    el = rv_to_elements(r, v)
    assert abs(np.rad2deg(el.inc) - 51.6) < 1e-9


def test_elliptic_elements():
    r_p = R_EARTH_EQ + 200e3
    r_a = R_EARTH_EQ + 800e3
    a = (r_p + r_a) / 2
    v_p = np.sqrt(MU_EARTH * (2 / r_p - 1 / a))
    el = rv_to_elements(np.array([r_p, 0, 0]), np.array([0, v_p, 0]))
    assert abs(el.perigee_altitude - 200e3) < 1.0
    assert abs(el.apogee_altitude - 800e3) < 1.0


def test_classification_ladder():
    target = OrbitTargetConfig(name="t", altitude_km=500.0, inclination_deg=97.4,
                               tol_sma_km=15.0, tol_inclination_deg=1.0)
    # target compliance
    r, v = circular_state(500e3, 97.4)
    out = classify_outcome(rv_to_elements(r, v), 500e3, target, "inserted")
    assert out["outcome"] == "target_orbit"
    # stable but wrong inclination
    r, v = circular_state(500e3, 90.0)
    out = classify_outcome(rv_to_elements(r, v), 500e3, target, "inserted")
    assert out["outcome"] == "stable_orbit"
    # low perigee -> orbital insertion only
    r_p, r_a = R_EARTH_EQ + 120e3, R_EARTH_EQ + 880e3
    a = (r_p + r_a) / 2
    v_p = np.sqrt(MU_EARTH * (2 / r_p - 1 / a))
    out = classify_outcome(
        rv_to_elements(np.array([r_p, 0, 0]), np.array([0, v_p, 0])), 500e3, target, "inserted"
    )
    assert out["outcome"] == "orbital_insertion"
    # reaching space is not orbit
    out = classify_outcome(None, 120e3, target, "impact")
    assert out["outcome"] == "reached_space"
    # suborbital
    out = classify_outcome(None, 80e3, target, "impact")
    assert out["outcome"] == "suborbital"


def test_eccentric_at_target_sma_not_target_orbit():
    """Energy right but orbit eccentric -> must NOT count as target orbit."""
    target = OrbitTargetConfig(name="t", altitude_km=500.0, tol_ecc=0.02)
    a = R_EARTH_EQ + 500e3
    r_p = a * (1 - 0.05)
    v_p = np.sqrt(MU_EARTH * (2 / r_p - 1 / a))
    out = classify_outcome(
        rv_to_elements(np.array([r_p, 0, 0]), np.array([0, v_p, 0])), 500e3, target, "inserted"
    )
    assert out["outcome"] != "target_orbit"
