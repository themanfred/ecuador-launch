"""High-level scenario runner: YAML -> flight -> metrics -> frozen run."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from ..config import MissionConfig, load_mission
from ..dynamics.propagator import AscentPropagator, Trajectory
from ..io.results import save_run
from .metrics import delta_v_budget, summary_metrics
from .orbit_targets import classify_outcome, rv_to_elements


def run_mission(
    mission: MissionConfig | str | Path,
    campaign: str = "adhoc",
    experiments_dir: str | Path = "experiments",
    save: bool = True,
    seed: int | None = None,
) -> tuple[Trajectory, dict, Path | None]:
    """Run one mission end to end.

    Returns (trajectory, summary, run_dir). ``run_dir`` is None when
    ``save=False``. Failures to reach orbit are reported in the summary
    (status + outcome + reasons), never masked.
    """
    m = load_mission(mission) if isinstance(mission, (str, Path)) else mission
    if seed is not None:
        m = m.model_copy(update={"seed": seed})
    traj = AscentPropagator(m).fly()
    ins = traj.insertion_state
    elements = rv_to_elements(ins[0], ins[1]) if ins else None
    max_alt = float(np.max(traj.alt)) if len(traj.t) else 0.0
    orbit = classify_outcome(elements, max_alt, m.target_orbit, traj.status)
    if elements is not None:
        orbit["raan_deg_epoch_relative"] = float(np.rad2deg(elements.raan))
        orbit["period_s"] = elements.period
    summary = {
        "inputs": {
            "azimuth_deg": m.azimuth_deg,
            "target_orbit": m.target_orbit.model_dump(),
            "payload_mass_kg": m.vehicle.payload_mass,
            "glow_kg": m.vehicle.glow,
            "data_labels": "site: " + m.site.data_label + "; vehicle: [ASSUMPTION] parametric",
        },
        "events": {k: float(v) for k, v in traj.events.items()},
        "orbit": orbit,
        "delta_v_budget": delta_v_budget(traj, m.site.latitude, m.azimuth),
        "flight": summary_metrics(traj),
        "validation": {"note": "run-level gates: see eqls validate"},
    }
    run_dir = None
    if save:
        run_dir = save_run(m, traj, summary, campaign=campaign, experiments_dir=experiments_dir)
    return traj, summary, run_dir
