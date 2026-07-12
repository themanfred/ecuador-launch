"""Site comparison (CLI `eqls compare`, PRD RF4).

For each site: pick the azimuth for the requested orbit (or use the
override), fly the nominal mission, solve max payload, and tabulate the
delta-v decomposition. Infeasible site/orbit combinations are reported
as such (e.g. eastward from S1 is flown physically but will be flagged
RED by the corridor module — feasibility here is energetic only).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml

from .config import MissionConfig, OrbitTargetConfig, SiteConfig
from .dynamics.propagator import AscentPropagator
from .mission.metrics import delta_v_budget
from .vehicle.models import Vehicle
from .vehicle.performance import max_payload, optimize_guidance

ORBIT_PRESETS: dict[str, dict] = {
    "eq500": {"name": "eq500", "altitude_km": 500.0, "inclination_deg": None},
    "sso500": {"name": "sso500", "altitude_km": 500.0, "inclination_deg": 97.4},
    "polar500": {"name": "polar500", "altitude_km": 500.0, "inclination_deg": 90.0},
    "i45": {"name": "i45", "altitude_km": 500.0, "inclination_deg": 45.0},
}

# Default ground azimuth per orbit family [E]: east for equatorial,
# ~193 southward for SSO, 180 for polar. Sites with south-blocked
# corridors still get the geometric azimuth; safety verdicts come from
# the corridors module, not from here.
_DEFAULT_AZIMUTH = {"eq500": 90.0, "sso500": 193.0, "polar500": 180.0, "i45": 45.0}


def _load_yaml(path: Path, key: str) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data.get(key, data)


def compare_sites(
    site_ids: list[str],
    orbit: str,
    vehicle_id: str,
    azimuth_deg: float | None = None,
    configs_dir: str | Path = "configs",
    experiments_dir: str | Path = "experiments",
    optimize: bool = False,
    payload_bounds: tuple[float, float] = (1.0, 5000.0),
) -> list[dict]:
    """Comparison table rows for the requested sites."""
    configs = Path(configs_dir)
    if orbit not in ORBIT_PRESETS:
        raise ValueError(f"unknown orbit preset {orbit!r}; options: {sorted(ORBIT_PRESETS)}")
    veh = Vehicle.model_validate(_load_yaml(configs / "vehicles" / f"{vehicle_id}.yaml", "vehicle"))
    rows: list[dict] = []
    for sid in site_ids:
        site = SiteConfig.model_validate(_load_yaml(configs / "sites" / f"{sid}.yaml", "site"))
        az = azimuth_deg if azimuth_deg is not None else _DEFAULT_AZIMUTH[orbit]
        mission = MissionConfig(
            name=f"compare_{sid}_{orbit}",
            site=site,
            vehicle=veh,
            azimuth_deg=az,
            target_orbit=OrbitTargetConfig(**ORBIT_PRESETS[orbit]),
        )
        # guidance: tuned reference profile [E]; optionally re-optimized
        mission.guidance.pitchover_time_s = 9.3
        mission.guidance.pitch_kick_deg = 2.69
        mission.guidance.stage2_pitch0_deg = 26.1
        mission.guidance.stage2_pitch1_deg = -2.0
        if optimize:
            sol = optimize_guidance(mission)
            for k, v in sol.params.items():
                setattr(mission.guidance, k, v)
        traj = AscentPropagator(mission).fly()
        bud = delta_v_budget(traj, site.latitude, mission.azimuth)
        pay = max_payload(mission, payload_bounds=payload_bounds)
        rows.append(
            {
                "site": sid,
                "azimuth_deg": az,
                "orbit": orbit,
                "vehicle": vehicle_id,
                "status": traj.status,
                "max_payload_kg": round(pay.max_payload_kg, 1) if pay.feasible else 0.0,
                "payload_feasible": pay.feasible,
                "dominant_constraint": pay.dominant_constraint,
                "rotation_pad_ms": round(bud["rotational_contribution_pad_ms"], 1),
                "gravity_loss_ms": round(bud["gravity_loss_ms"], 1),
                "aero_loss_ms": round(bud["aero_loss_ms"], 1),
                "steering_loss_ms": round(bud["steering_loss_ms"], 1),
                "propulsive_dv_ms": round(bud["propulsive_dv_ms"], 1),
                "closure_residual_ms": round(bud["closure_residual_ms"], 2),
            }
        )
    return rows
