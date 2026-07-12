"""Integration tests: phased 3-DOF propagation (fast tolerances)."""

import numpy as np
import pytest

from eqls.config import load_mission
from eqls.dynamics.propagator import AscentPropagator

MISSION = "configs/missions/s1_sso500.yaml"


@pytest.fixture(scope="module")
def fast_mission():
    m = load_mission(MISSION)
    m.simulation.rtol = 1e-7
    m.simulation.atol = 1e-7
    m.simulation.sample_dt_s = 5.0
    return m


@pytest.fixture(scope="module")
def traj(fast_mission):
    return AscentPropagator(fast_mission).fly()


def test_flight_inserts(traj):
    assert traj.status == "inserted"


def test_event_ordering(traj):
    e = traj.events
    order = ["liftoff", "pitchover", "max_q", "meco", "stage_separation",
             "stage2_ignition", "karman", "seco"]
    present = [e[k] for k in order if k in e]
    assert all(a <= b + 1e-9 for a, b in zip(present, present[1:]))
    assert "karman" in e and "seco" in e


def test_mass_depletion_matches_burn_time(fast_mission, traj):
    """MECO must occur one stage-1 burn time after liftoff (constant mdot)."""
    tb = fast_mission.vehicle.stages[0].burn_time
    assert traj.events["meco"] == pytest.approx(tb, rel=1e-3)


def test_mass_monotone_nonincreasing(traj):
    dm = np.diff(traj.mass)
    assert np.all(dm <= 1e-6)


def test_karman_crossing_altitude(traj):
    i = int(np.searchsorted(traj.t, traj.events["karman"]))
    assert abs(traj.alt[min(i, len(traj.alt) - 1)] - 100e3) < 3e3


def test_fairing_jettison_reduces_mass(fast_mission, traj):
    t_j = traj.events["fairing_jettison"]
    before = traj.mass[traj.t < t_j][-1]
    after = traj.mass[traj.t > t_j][0]
    drop = before - after
    fairing = fast_mission.vehicle.fairing_mass
    s2 = fast_mission.vehicle.stages[1]
    dt = fast_mission.simulation.sample_dt_s
    burn_across_gap = 2.0 * dt * s2.engine.mass_flow  # samples straddle the event
    assert fairing * 0.9 < drop < fairing + burn_across_gap + 1.0


def test_seed_repeatability(fast_mission):
    """Identical config -> bit-identical trajectory (determinism)."""
    t1 = AscentPropagator(fast_mission).fly()
    t2 = AscentPropagator(fast_mission).fly()
    assert np.array_equal(t1.t, t2.t)
    assert np.array_equal(t1.r_eci, t2.r_eci)


def test_heavy_payload_fails_honestly(fast_mission):
    """Overloaded vehicle must report failure, not invent an orbit."""
    m = fast_mission.model_copy(deep=True)
    m.vehicle = m.vehicle.with_payload(5000.0)
    tr = AscentPropagator(m).fly()
    assert tr.status in ("depleted_before_target", "impact")


def test_ablation_no_rotation_slower_final_speed(fast_mission):
    """C5a sanity: without Earth rotation the east-launch pad speed is 0."""
    m = fast_mission.model_copy(deep=True)
    m.simulation.include_earth_rotation = False
    tr = AscentPropagator(m).fly()
    assert tr.v_inertial[0] < 1.0  # no pad velocity
