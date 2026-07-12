"""Regression tests: delta-v budget closure and payload monotonicity."""

import numpy as np
import pytest

from eqls.config import load_mission
from eqls.dynamics.propagator import AscentPropagator
from eqls.mission.metrics import delta_v_budget
from eqls.vehicle.performance import _flight_margin


@pytest.fixture(scope="module")
def mission():
    m = load_mission("configs/missions/s7_eq500.yaml")
    m.simulation.rtol = 1e-7
    m.simulation.atol = 1e-7
    m.simulation.sample_dt_s = 2.0
    return m


def test_budget_closure(mission):
    """|v_f|-|v_0| must equal dv_prop - losses to within sampling error."""
    traj = AscentPropagator(mission).fly()
    b = delta_v_budget(traj, mission.site.latitude, mission.azimuth)
    assert abs(b["closure_residual_ms"]) < 0.02 * b["propulsive_dv_ms"]  # <2 %
    assert b["gravity_loss_ms"] > 0
    assert b["aero_loss_ms"] > 0
    assert b["rotational_contribution_pad_ms"] == pytest.approx(464.9, abs=1.0)


@pytest.mark.slow
def test_payload_margin_monotone_decreasing(mission):
    """More payload -> less propellant margin (physical property test)."""
    margins = []
    for payload in (200.0, 350.0, 500.0):
        m = mission.model_copy(deep=True)
        m.vehicle = m.vehicle.with_payload(payload)
        traj = AscentPropagator(m).fly()
        margin, _ = _flight_margin(m, traj)
        margins.append(margin)
    assert margins[0] > margins[1] > margins[2]
