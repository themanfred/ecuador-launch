"""Unit tests: US Standard Atmosphere 1976 against tabulated values [D]."""

import numpy as np
import pytest

from eqls.dynamics.atmosphere import USStandardAtmosphere1976


@pytest.fixture(scope="module")
def atmo():
    return USStandardAtmosphere1976()


def test_sea_level(atmo):
    s = atmo.at(0.0)
    assert abs(s.temperature - 288.15) < 1e-9
    assert abs(s.pressure - 101325.0) < 1e-6
    assert abs(s.density - 1.225) < 5e-4
    assert abs(s.speed_of_sound - 340.29) < 0.05


def test_tropopause(atmo):
    """11 km geopotential = ~11.019 km geometric: T=216.65 K, p~22632 Pa."""
    s = atmo.at(11019.1)
    assert abs(s.temperature - 216.65) < 0.01
    assert abs(s.pressure - 22632.06) / 22632.06 < 1e-3


def test_stratopause_region(atmo):
    """47 km geopot (~47.35 km geometric): T = 270.65 K, p ~ 110.9 Pa."""
    s = atmo.at(47_350.0)
    assert abs(s.temperature - 270.65) < 0.05
    assert abs(s.pressure - 110.9) / 110.9 < 2e-3


def test_above_86km_vallado(atmo):
    s = atmo.at(200_000.0)
    assert s.density == pytest.approx(2.789e-10, rel=0.05)
    assert s.pressure == 0.0


def test_zero_policy():
    a = USStandardAtmosphere1976("zero")
    assert a.at(90_000.0).density == 0.0


def test_above_1000km_zero(atmo):
    assert atmo.at(1_500_000.0).density == 0.0


def test_negative_altitude_clamped(atmo):
    s = atmo.at(-500.0)
    assert s.clamped
    assert abs(s.pressure - 101325.0) < 1e-6


def test_density_monotonic_decrease(atmo):
    alts = np.linspace(0, 999_000, 500)
    rho = [atmo.at(h).density for h in alts]
    assert all(a >= b or b < 1e-12 for a, b in zip(rho, rho[1:]))


def test_density_scale():
    a = USStandardAtmosphere1976(density_scale=1.1)
    assert abs(a.at(0.0).density / 1.225 - 1.1) < 1e-3


def test_bad_policy_raises():
    with pytest.raises(ValueError):
        USStandardAtmosphere1976("extrapolate_silently")
