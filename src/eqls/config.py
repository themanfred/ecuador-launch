"""Typed YAML configuration models for EQLS.

Degrees and kilometers are accepted ONLY here, at the configuration
boundary (fields suffixed ``_deg`` / ``_km``); everything exposed to the
simulation core is converted to SI + radians via properties.

Every scenario originates from YAML (project rule). Site/vehicle entries
may be inlined in a mission file or referenced by id, resolved against
``configs/sites/<id>.yaml`` and ``configs/vehicles/<id>.yaml``.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Literal

import numpy as np
import yaml
from pydantic import BaseModel, Field

from .vehicle.models import Vehicle


class SiteConfig(BaseModel):
    """Launch site definition (geodetic, WGS-84)."""

    id: str
    name: str
    latitude_deg: float = Field(ge=-90, le=90)
    longitude_deg: float = Field(ge=-180, le=180)
    altitude_m: float = 0.0
    country: str = ""
    data_label: Literal["[D]", "[E]", "[ASSUMPTION]"] = "[E]"
    source: str = ""
    notes: str = ""

    @property
    def latitude(self) -> float:
        """Geodetic latitude [rad]."""
        return float(np.deg2rad(self.latitude_deg))

    @property
    def longitude(self) -> float:
        """Longitude [rad]."""
        return float(np.deg2rad(self.longitude_deg))


class OrbitTargetConfig(BaseModel):
    """Target orbit and success tolerances."""

    name: str = "leo500"
    altitude_km: float = Field(gt=100, description="Circular target altitude [km]")
    inclination_deg: float | None = Field(
        default=None, ge=0, le=180, description="Target inclination; None = free"
    )
    tol_sma_km: float = Field(default=15.0, gt=0, description="Semi-major-axis tolerance [km]")
    tol_inclination_deg: float = Field(default=0.5, gt=0)
    tol_ecc: float = Field(default=0.02, gt=0, description="Eccentricity tolerance for circular targets")
    min_perigee_km: float = Field(default=140.0, description="Stable-orbit perigee floor [km] [ASSUMPTION]")

    @property
    def altitude(self) -> float:
        return self.altitude_km * 1000.0

    @property
    def inclination(self) -> float | None:
        return None if self.inclination_deg is None else float(np.deg2rad(self.inclination_deg))


class GuidanceConfig(BaseModel):
    """Parametric open-loop gravity-turn profile [ASSUMPTION].

    Stage 1: vertical rise -> linear pitch kick toward the launch azimuth
    -> thrust aligned with atmosphere-relative velocity (gravity turn).
    Stage 2: linear pitch program (angle above local horizontal, in the
    plane of the current velocity) from ``stage2_pitch0_deg`` to
    ``stage2_pitch1_deg`` across the burn. No closed-loop control.
    """

    pitchover_time_s: float = Field(default=10.0, ge=0)
    pitch_kick_deg: float = Field(default=4.0, ge=0, le=45)
    kick_duration_s: float = Field(default=8.0, gt=0)
    stage2_pitch0_deg: float = Field(default=20.0, ge=-10, le=89)
    stage2_pitch1_deg: float = Field(default=0.0, ge=-10, le=89)


class SimulationConfig(BaseModel):
    """Integrator and model options."""

    max_time_s: float = Field(default=1500.0, gt=0)
    sample_dt_s: float = Field(default=1.0, gt=0)
    rtol: float = Field(default=1e-9, gt=0)
    atol: float = Field(default=1e-9, gt=0)
    include_j2: bool = True
    include_drag: bool = True
    include_earth_rotation: bool = True
    upper_atmosphere: Literal["vallado_exponential", "zero"] = "vallado_exponential"
    cutoff_mode: Literal["energy_target", "depletion"] = "energy_target"
    post_insertion_coast_s: float = Field(default=0.0, ge=0)
    # Monte Carlo environment dispersions (nominal = no perturbation)
    density_scale: float = Field(default=1.0, gt=0, description="Atmospheric density multiplier [-]")
    wind_east_ms: float = Field(default=0.0, description="Equivalent steady wind, east [m/s] [ASSUMPTION]")
    wind_north_ms: float = Field(default=0.0, description="Equivalent steady wind, north [m/s] [ASSUMPTION]")


class MissionConfig(BaseModel):
    """One fully-specified scenario (site x vehicle x azimuth x orbit)."""

    name: str
    site: SiteConfig
    vehicle: Vehicle
    azimuth_deg: float = Field(ge=0, lt=360, description="Ground-relative launch azimuth [deg]")
    target_orbit: OrbitTargetConfig
    guidance: GuidanceConfig = GuidanceConfig()
    simulation: SimulationConfig = SimulationConfig()
    payload_mass_kg: float | None = Field(
        default=None, ge=0, description="Mission-level payload override [kg]"
    )
    seed: int = 42
    description: str = ""

    def model_post_init(self, __context) -> None:
        if self.payload_mass_kg is not None:
            object.__setattr__(
                self, "vehicle", self.vehicle.with_payload(self.payload_mass_kg)
            )

    @property
    def azimuth(self) -> float:
        """Launch azimuth [rad, clockwise from north]."""
        return float(np.deg2rad(self.azimuth_deg))


def _configs_root(start: Path) -> Path | None:
    """Walk up from ``start`` looking for a ``configs`` directory."""
    for p in [start, *start.parents]:
        if (p / "configs").is_dir():
            return p / "configs"
        if p.name == "configs":
            return p
    return None


def _resolve_ref(entry: Any, kind: str, cfg_path: Path) -> dict:
    """Resolve a string reference like ``site: s1`` to its YAML dict."""
    if isinstance(entry, dict):
        return entry
    if not isinstance(entry, str):
        raise TypeError(f"{kind} must be an id string or an inline mapping")
    root = _configs_root(cfg_path.parent)
    if root is None:
        raise FileNotFoundError(
            f"cannot resolve {kind} id {entry!r}: no configs/ directory found above {cfg_path}"
        )
    ref = root / f"{kind}s" / f"{entry}.yaml"
    if not ref.exists():
        raise FileNotFoundError(f"{kind} config not found: {ref}")
    with open(ref, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data[kind] if kind in data else data


def load_mission(path: str | Path) -> MissionConfig:
    """Load and validate a mission YAML, resolving site/vehicle references.

    Parameters
    ----------
    path : str or Path
        Mission YAML file. Top-level key ``mission`` is optional.

    Returns
    -------
    MissionConfig
    """
    path = Path(path)
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    data = raw.get("mission", raw)
    data = dict(data)
    data["site"] = _resolve_ref(data["site"], "site", path)
    data["vehicle"] = _resolve_ref(data["vehicle"], "vehicle", path)
    return MissionConfig.model_validate(data)


def config_hash(model: BaseModel) -> str:
    """Deterministic SHA-256 hash of a fully-resolved config (for provenance)."""
    payload = json.dumps(model.model_dump(mode="json"), sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def dump_resolved(model: BaseModel, path: str | Path) -> None:
    """Write the fully-resolved configuration as YAML (frozen run record)."""
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(model.model_dump(mode="json"), f, sort_keys=False, allow_unicode=True)
