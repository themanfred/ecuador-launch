"""Smoke tests: figures render headless and carry the scope note."""

import pytest

from eqls.config import load_mission
from eqls.dynamics.propagator import AscentPropagator
from eqls.mission.metrics import delta_v_budget


@pytest.fixture(scope="module")
def traj_and_mission():
    m = load_mission("configs/missions/s1_sso500.yaml")
    m.simulation.rtol = 1e-7
    m.simulation.atol = 1e-7
    m.simulation.sample_dt_s = 5.0
    return AscentPropagator(m).fly(), m


def test_3d_figure(tmp_path, traj_and_mission):
    from eqls.visualization.trajectory_3d import plot_trajectory_3d_matplotlib

    traj, m = traj_and_mission
    out = plot_trajectory_3d_matplotlib(
        [("test", traj)], tmp_path / "t3d.png", target_altitude_m=500e3,
        repro_command="eqls visualize test --mode 3d",
    )
    assert out.exists() and out.stat().st_size > 10_000


def test_profiles_figure(tmp_path, traj_and_mission):
    from eqls.visualization.profiles import plot_profiles

    traj, _ = traj_and_mission
    out = plot_profiles(traj, tmp_path / "prof.png", title="test")
    assert out.exists() and out.stat().st_size > 10_000


def test_dv_budget_figure(tmp_path, traj_and_mission):
    from eqls.visualization.profiles import plot_dv_budget

    traj, m = traj_and_mission
    b = delta_v_budget(traj, m.site.latitude, m.azimuth)
    out = plot_dv_budget(b, tmp_path / "dv.png")
    assert out.exists()


def test_plotly_html(tmp_path, traj_and_mission):
    pytest.importorskip("plotly")
    from eqls.visualization.trajectory_3d import plot_trajectory_3d_plotly

    traj, _ = traj_and_mission
    out = plot_trajectory_3d_plotly([("test", traj)], tmp_path / "t3d.html")
    text = out.read_text(encoding="utf-8")
    assert "3-DOF feasibility simulation" in text
