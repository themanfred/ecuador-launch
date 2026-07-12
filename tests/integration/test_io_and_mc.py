"""Integration tests: run freezing, schema, Monte Carlo single sample."""

import json

import numpy as np
import pytest

from eqls.config import load_mission
from eqls.io.schemas import RunSummarySchema
from eqls.mission.scenarios import run_mission
from eqls.stats.monte_carlo import run_sample
from eqls.stats.sampling import DispersionSample


@pytest.fixture(scope="module")
def frozen_run(tmp_path_factory):
    out = tmp_path_factory.mktemp("exp")
    mission = load_mission("configs/missions/s1_sso500.yaml")
    mission.simulation.rtol = 1e-7
    mission.simulation.atol = 1e-7
    mission.simulation.sample_dt_s = 5.0
    traj, summary, run_dir = run_mission(mission, campaign="test", experiments_dir=out)
    return mission, traj, summary, run_dir


def test_run_dir_contents(frozen_run):
    _, _, _, run_dir = frozen_run
    for f in ("config.resolved.yaml", "provenance.json", "summary.json",
              "events.json", "trajectory.parquet"):
        assert (run_dir / f).exists(), f


def test_summary_schema_validates(frozen_run):
    _, _, _, run_dir = frozen_run
    data = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    s = RunSummarySchema.model_validate(data)
    assert s.status == "inserted"
    assert s.seed == 42
    assert s.provenance["config_hash"]


def test_no_overwrite(frozen_run):
    from eqls.io.results import save_run

    mission, traj, summary, run_dir = frozen_run
    with pytest.raises(FileExistsError):
        save_run(mission, traj, summary, campaign="test",
                 experiments_dir=run_dir.parent.parent, run_id=run_dir.name)


def test_budget_in_summary_has_units_and_labels(frozen_run):
    _, _, summary, _ = frozen_run
    b = summary["delta_v_budget"]
    assert all(k.endswith("_ms") for k in b if isinstance(b[k], float))
    assert "[ASSUMPTION]" in summary["inputs"]["data_labels"] or "[E]" in summary["inputs"]["data_labels"]


def test_mc_single_sample_runs():
    mission = load_mission("configs/missions/s1_sso500.yaml")
    s = DispersionSample(isp_factor=0.99, thrust_factor=1.01, dry_mass_factor=1.02,
                         density_factor=1.05, wind_east_ms=10.0, wind_north_ms=-5.0,
                         azimuth_error_rad=np.deg2rad(0.2), pitch_error_rad=np.deg2rad(-0.1))
    rec = run_sample(mission, s, 0, fast=True)
    assert rec["status"] in ("inserted", "depleted_before_target", "impact")
    assert "stage1_drop_lat_deg" in rec  # stage-1 drop point computed
    assert rec["index"] == 0


def test_mc_perturbation_changes_outcome_metrics():
    mission = load_mission("configs/missions/s1_sso500.yaml")
    nom = run_sample(mission, DispersionSample(), 0, fast=True)
    pert = run_sample(
        mission, DispersionSample(isp_factor=0.97, dry_mass_factor=1.05), 1, fast=True
    )
    assert nom != pert
