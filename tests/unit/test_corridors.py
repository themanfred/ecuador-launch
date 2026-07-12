"""Unit tests: corridor classification, dogleg, IIP publication policy."""

import numpy as np
import pytest

from eqls.corridors.classification import (
    AzimuthVerdict,
    CorridorRules,
    classify_azimuth,
    wilson_interval,
)
from eqls.corridors.dogleg import dogleg_penalty
from eqls.corridors.iip import IIPTrace, published_trace


def test_green_needs_mc():
    r = CorridorRules()
    v = classify_azimuth(190.0, 200.0, 300.0, r)
    assert v.verdict == "AMBER"  # nominal-only can never be GREEN
    # NOTE: with k=0 the Wilson CI upper bound stays above the 3e-3 cap
    # until n ~ 1250, so N=500 (PRD suggestion) cannot reach GREEN under
    # its own CI rule — documented PRD inconsistency (docs/decisions.md).
    v = classify_azimuth(190.0, 200.0, 300.0, r, n_mc_violations=0, n_mc_samples=500)
    assert v.verdict == "AMBER"
    v = classify_azimuth(190.0, 200.0, 300.0, r, n_mc_violations=0, n_mc_samples=2000)
    assert v.verdict == "GREEN"


def test_red_on_clearance():
    r = CorridorRules()
    v = classify_azimuth(90.0, 20.0, 300.0, r, n_mc_violations=0, n_mc_samples=500)
    assert v.verdict == "RED"
    assert any("coast clearance" in c for c in v.causes)


def test_red_on_overflight():
    r = CorridorRules()
    v = classify_azimuth(90.0, 500.0, 500.0, r, overflight_critical_phase=True,
                         n_mc_violations=0, n_mc_samples=500)
    assert v.verdict == "RED"


def test_amber_near_threshold():
    r = CorridorRules()
    v = classify_azimuth(190.0, 55.0, 300.0, r, n_mc_violations=0, n_mc_samples=500)
    assert v.verdict == "AMBER"


def test_mc_violation_probability_gate():
    r = CorridorRules()
    v = classify_azimuth(190.0, 200.0, 300.0, r, n_mc_violations=5, n_mc_samples=500)
    assert v.verdict in ("AMBER", "RED")
    assert v.violation_probability == pytest.approx(0.01)


def test_wilson_interval_props():
    lo, hi = wilson_interval(0, 500)
    assert lo == 0.0 and 0 < hi < 0.01
    lo2, hi2 = wilson_interval(5, 500)
    assert lo2 > 0 and hi2 > hi


def test_dogleg_impulsive_bound():
    d = dogleg_penalty(10.0, 3000.0)
    assert d.dv_penalty_ms == pytest.approx(2 * 3000 * np.sin(np.deg2rad(5)), rel=1e-12)
    assert not d.within_budget  # 523 m/s > 400
    d2 = dogleg_penalty(5.0, 2000.0)
    assert d2.within_budget
    assert 0.9 < d2.payload_factor < 1.0


def test_published_trace_resolution_floor():
    tr = IIPTrace(
        t=np.array([0.0, 1.0]), lat_deg=np.array([-3.123456, -3.223456]),
        lon_deg=np.array([-81.51234, -81.61234]), source_altitude_m=np.array([1e4, 2e4]),
        valid=np.array([True, True]),
    )
    with pytest.raises(ValueError):
        published_trace(tr, resolution_deg=0.01)  # finer than policy floor
    feat = published_trace(tr, resolution_deg=0.1)
    for lon, lat in feat["geometry"]["coordinates"]:
        assert abs(lon * 10 - round(lon * 10)) < 1e-9  # quantized to 0.1 deg
        assert abs(lat * 10 - round(lat * 10)) < 1e-9
