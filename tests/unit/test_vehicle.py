"""Unit tests: vehicle models, staging bookkeeping, Tsiolkovsky sizing."""

import numpy as np
import pytest
from pydantic import ValidationError

from eqls.constants import G0
from eqls.vehicle.models import DragModel, Engine, Stage, Vehicle
from eqls.vehicle.sizing import size_two_stage, tsiolkovsky_dv
from eqls.vehicle.staging import dry_stack_mass, stack_wet_mass


@pytest.fixture
def vehicle():
    return Vehicle(
        name="test",
        stages=[
            Stage(name="s1", dry_mass=1000.0, propellant_mass=10000.0,
                  engine=Engine(thrust_sl=200e3, thrust_vac=220e3, isp_sl=280, isp_vac=308)),
            Stage(name="s2", dry_mass=300.0, propellant_mass=2500.0,
                  engine=Engine(thrust_sl=30e3, thrust_vac=33e3, isp_sl=310, isp_vac=341)),
        ],
        fairing_mass=100.0,
        drag=DragModel(frontal_area=2.0),
        payload_mass=400.0,
    )


def test_glow(vehicle):
    assert vehicle.glow == 1000 + 10000 + 300 + 2500 + 100 + 400


def test_engine_mass_flow_consistency(vehicle):
    """Constant-mdot model: thrust ratio must equal Isp ratio."""
    e = vehicle.stages[0].engine
    assert abs(e.thrust_sl / e.thrust_vac - e.isp_sl / e.isp_vac) < 1e-12
    assert abs(e.mass_flow - e.thrust_vac / (e.isp_vac * G0)) < 1e-12
    assert abs(e.isp_at_pressure(0.0) - e.isp_vac) < 1e-9
    assert abs(e.isp_at_pressure(101325.0) - e.isp_sl) < 1e-9


def test_burn_time(vehicle):
    s = vehicle.stages[0]
    assert abs(s.burn_time - s.propellant_mass / s.engine.mass_flow) < 1e-9


def test_stack_masses(vehicle):
    assert dry_stack_mass(vehicle, 0, True) == 1000 + 2800 + 100 + 400
    assert dry_stack_mass(vehicle, 1, False) == 300 + 400
    assert stack_wet_mass(vehicle, 1, True) == 2800 + 100 + 400


def test_with_payload_copy(vehicle):
    v2 = vehicle.with_payload(50.0)
    assert v2.payload_mass == 50.0
    assert vehicle.payload_mass == 400.0  # original untouched


def test_engine_validation():
    with pytest.raises(ValidationError):
        Engine(thrust_sl=200e3, thrust_vac=100e3, isp_sl=280, isp_vac=310)


def test_drag_table_interp():
    d = DragModel(frontal_area=1.0)
    assert d.cd(0.0) == pytest.approx(0.30)
    assert d.cd(1.2) == pytest.approx(0.55)
    assert d.cd(100.0) == pytest.approx(0.25)  # clamped high end
    assert 0.25 <= d.cd(2.5) <= 0.55


def test_tsiolkovsky():
    assert abs(tsiolkovsky_dv(300.0, 10.0, 5.0) - 300 * G0 * np.log(2)) < 1e-9
    with pytest.raises(ValueError):
        tsiolkovsky_dv(300.0, 5.0, 10.0)


def test_size_two_stage_closes_dv():
    """Sized stages must give back the requested ideal Delta-v."""
    payload, dv = 500.0, 9300.0
    s1, s2 = size_two_stage(payload, dv, isp1=293, isp2=340, eps1=0.08, eps2=0.10)
    m0_2 = payload + s2.wet_mass
    dv2 = tsiolkovsky_dv(340, m0_2, payload + s2.dry_mass)
    m0_1 = m0_2 + s1.wet_mass
    dv1 = tsiolkovsky_dv(293, m0_1, m0_2 + s1.dry_mass)
    assert abs((dv1 + dv2) - dv) / dv < 1e-9


def test_size_two_stage_infeasible():
    with pytest.raises(ValueError):
        size_two_stage(500.0, 30000.0, isp1=290, isp2=340, eps1=0.15, eps2=0.15)
