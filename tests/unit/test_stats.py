"""Unit tests: LHS sampling reproducibility and dispersion ellipses."""

import numpy as np
import pytest

from eqls.stats.ellipses import fit_ellipses
from eqls.stats.sampling import DispersionSpec, lhs_samples


def test_lhs_reproducible_with_seed():
    spec = DispersionSpec()
    a = lhs_samples(spec, 50, seed=123)
    b = lhs_samples(spec, 50, seed=123)
    assert all(x == y for x, y in zip(a, b))


def test_lhs_differs_across_seeds():
    spec = DispersionSpec()
    a = lhs_samples(spec, 50, seed=1)
    b = lhs_samples(spec, 50, seed=2)
    assert any(x != y for x, y in zip(a, b))


def test_lhs_marginal_scales():
    spec = DispersionSpec()
    s = lhs_samples(spec, 4000, seed=7)
    isp = np.array([x.isp_factor for x in s])
    thrust = np.array([x.thrust_factor for x in s])
    dens = np.array([x.density_factor for x in s])
    assert abs(np.std(isp - 1.0) - spec.isp_rel_sigma) < 0.002
    assert abs(np.std(thrust - 1.0) - spec.thrust_rel_sigma) < 0.004
    assert abs(np.median(dens) - 1.0) < 0.01  # lognormal: median at nominal
    wind = np.hypot([x.wind_east_ms for x in s], [x.wind_north_ms for x in s])
    assert np.max(wind) <= spec.wind_max_q_ms + 1e-9  # truncated at 3 sigma


def test_ellipse_recovers_synthetic_covariance():
    rng = np.random.default_rng(0)
    n = 5000
    sx_km, sy_km = 30.0, 10.0  # sigma east, north
    lat0, lon0 = -5.0, -82.0
    x = rng.normal(0, sx_km * 1000, n)
    y = rng.normal(0, sy_km * 1000, n)
    lat = lat0 + np.rad2deg(y / 6378137.0)
    lon = lon0 + np.rad2deg(x / (6378137.0 * np.cos(np.deg2rad(lat0))))
    e1, e2, e3 = fit_ellipses(lat, lon)
    assert e3.k_sigma == 3.0
    assert e1.semi_major_km == pytest.approx(sx_km, rel=0.08)
    assert e1.semi_minor_km == pytest.approx(sy_km, rel=0.08)
    assert e3.semi_major_km == pytest.approx(3 * sx_km, rel=0.08)
    # major axis is east-west -> orientation ~90 deg from north
    assert abs(e1.orientation_deg - 90.0) < 8.0


def test_ellipse_published_resolution():
    rng = np.random.default_rng(1)
    lat = -5.0 + rng.normal(0, 0.05, 100)
    lon = -82.0 + rng.normal(0, 0.05, 100)
    (e,) = fit_ellipses(lat, lon, k_sigmas=(3.0,))
    pub = e.published()
    assert pub["center_lat_deg"] == round(pub["center_lat_deg"], 1)  # 0.1 deg floor
    assert "not operational" in pub["note"]


def test_ellipse_needs_points():
    with pytest.raises(ValueError):
        fit_ellipses(np.array([np.nan]), np.array([np.nan]))
