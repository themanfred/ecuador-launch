"""Unit tests: climate availability with synthetic data (no downloads)."""

import numpy as np

from eqls.climate.metrics import compare_sites
from eqls.climate.windows import CommitCriteria, availability


def test_availability_synthetic():
    rng = np.random.default_rng(0)
    n = 24 * 365
    wind = rng.rayleigh(6.0, n)  # mostly under 15 m/s
    precip = rng.exponential(0.1, n)
    rep = availability(wind, precip, criteria=CommitCriteria())
    assert 0.5 < rep["go_fraction"] < 1.0
    assert rep["n_hours"] == n
    assert "[ASSUMPTION]" in rep["criteria"]["label"]


def test_availability_all_bad():
    wind = np.full(100, 30.0)
    precip = np.zeros(100)
    rep = availability(wind, precip)
    assert rep["go_fraction"] == 0.0


def test_compare_sites_ci():
    rng = np.random.default_rng(1)
    a = (rng.random(24 * 200) < 0.8).astype(float)
    b = (rng.random(24 * 200) < 0.6).astype(float)
    rep = compare_sites(a, b, n_bootstrap=500, seed=2)
    assert rep["difference"] > 0.15
    assert rep["ci95"][0] < rep["difference"] < rep["ci95"][1]
    assert "preliminary" in rep["label"]
