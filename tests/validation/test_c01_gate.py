"""Validation gate C0.1 as a permanent regression test."""

import pytest

from eqls.validation.analytic_orbit import GATE_TOLERANCE, run_gate


@pytest.mark.validation
def test_c01_analytic_circular_orbit():
    rep = run_gate()
    assert rep["passed"], rep
    assert rep["velocity_rel_error"] < GATE_TOLERANCE
    assert rep["position_return_rel_error"] < GATE_TOLERANCE
    assert rep["energy_drift_rel"] < GATE_TOLERANCE
    assert rep["ang_momentum_drift_rel"] < GATE_TOLERANCE
    # analytic reference values from the PRD
    assert rep["velocity_analytic_ms"] == pytest.approx(7612.6, abs=0.1)
    assert rep["period_analytic_s"] == pytest.approx(5677.0, abs=0.5)
