"""Parametric two-stage vehicle models for EQLS.

All masses in kg, thrust in N, Isp in s, areas in m^2. The vehicle is a
*class representative*, not any real commercial design [ASSUMPTION].
Thrust/Isp vary with ambient pressure through a constant mass-flow model:
``mdot = T_vac / (Isp_vac * g0)`` and ``T(p) = T_vac - (T_vac - T_sl) * p/p0``.

No combustion, injector, or chamber modeling is included (out of scope,
dual-use restriction).
"""

from __future__ import annotations

import numpy as np
from pydantic import BaseModel, Field, model_validator

from ..constants import G0, P0_SEA_LEVEL


class Engine(BaseModel):
    """Pressure-interpolated engine performance (per single engine)."""

    name: str = "generic"
    thrust_sl: float = Field(gt=0, description="Sea-level thrust [N]")
    thrust_vac: float = Field(gt=0, description="Vacuum thrust [N]")
    isp_sl: float = Field(gt=0, description="Sea-level specific impulse [s]")
    isp_vac: float = Field(gt=0, description="Vacuum specific impulse [s]")

    @model_validator(mode="after")
    def _check(self) -> "Engine":
        if self.thrust_vac < self.thrust_sl:
            raise ValueError("thrust_vac must be >= thrust_sl")
        return self

    @property
    def mass_flow(self) -> float:
        """Propellant mass flow [kg/s], constant (vacuum reference)."""
        return self.thrust_vac / (self.isp_vac * G0)

    def thrust_at_pressure(self, p_amb: float) -> float:
        """Thrust [N] at ambient pressure ``p_amb`` [Pa]."""
        return self.thrust_vac - (self.thrust_vac - self.thrust_sl) * p_amb / P0_SEA_LEVEL

    def isp_at_pressure(self, p_amb: float) -> float:
        """Effective Isp [s] at ambient pressure ``p_amb`` [Pa]."""
        return self.thrust_at_pressure(p_amb) / (self.mass_flow * G0)


class Stage(BaseModel):
    """One vehicle stage."""

    name: str
    dry_mass: float = Field(gt=0, description="Stage dry mass [kg]")
    propellant_mass: float = Field(gt=0, description="Usable propellant [kg]")
    engine: Engine
    n_engines: int = Field(ge=1, default=1)
    throttle: float = Field(gt=0, le=1.0, default=1.0, description="Constant throttle [-]")

    @property
    def wet_mass(self) -> float:
        """Stage wet mass [kg] = dry + propellant."""
        return self.dry_mass + self.propellant_mass

    @property
    def burn_time(self) -> float:
        """Nominal burn time [s] at constant throttle."""
        return self.propellant_mass / (self.engine.mass_flow * self.n_engines * self.throttle)

    @property
    def structural_fraction(self) -> float:
        """epsilon = dry / (dry + propellant) [-]."""
        return self.dry_mass / self.wet_mass


class DragModel(BaseModel):
    """Tabular Cd(Mach) for a generic slender body [ASSUMPTION].

    Default table spans the 0.25-0.55 range quoted in the PRD, with the
    usual transonic peak (open literature shape, e.g. Sutton fig. 4-x class
    curves).
    """

    frontal_area: float = Field(gt=0, description="Reference frontal area [m^2]")
    mach_table: list[float] = Field(
        default=[0.0, 0.6, 0.8, 1.0, 1.2, 1.5, 2.0, 3.0, 5.0, 8.0, 25.0]
    )
    cd_table: list[float] = Field(
        default=[0.30, 0.29, 0.32, 0.48, 0.55, 0.50, 0.42, 0.33, 0.27, 0.25, 0.25]
    )

    @model_validator(mode="after")
    def _check(self) -> "DragModel":
        if len(self.mach_table) != len(self.cd_table):
            raise ValueError("mach_table and cd_table must have equal length")
        if sorted(self.mach_table) != self.mach_table:
            raise ValueError("mach_table must be ascending")
        return self

    def cd(self, mach: float) -> float:
        """Drag coefficient [-] at ``mach`` (clamped table interpolation)."""
        return float(np.interp(mach, self.mach_table, self.cd_table))


class Vehicle(BaseModel):
    """Two-stage expendable vehicle with fairing and payload."""

    name: str
    stages: list[Stage] = Field(min_length=1, max_length=3)
    fairing_mass: float = Field(ge=0, default=0.0, description="Fairing mass [kg]")
    fairing_jettison_altitude: float = Field(
        gt=0, default=110_000.0, description="Fairing jettison geodetic altitude [m] [ASSUMPTION]"
    )
    interstage_coast: float = Field(
        ge=0, default=5.0, description="Coast between stage sep and next ignition [s]"
    )
    drag: DragModel
    payload_mass: float = Field(ge=0, default=0.0, description="Payload [kg]")
    propellant_type: str = Field(default="LOX/RP-1", description="Label only; physics via Isp")

    @property
    def glow(self) -> float:
        """Gross liftoff mass [kg]."""
        return sum(s.wet_mass for s in self.stages) + self.fairing_mass + self.payload_mass

    def mass_above_stage(self, stage_index: int, fairing_attached: bool = True) -> float:
        """Mass [kg] carried by stage ``stage_index`` (payload + upper stages + fairing)."""
        m = self.payload_mass + sum(s.wet_mass for s in self.stages[stage_index + 1 :])
        if fairing_attached:
            m += self.fairing_mass
        return m

    def with_payload(self, payload_mass: float) -> "Vehicle":
        """Copy of this vehicle with a different payload mass [kg]."""
        return self.model_copy(update={"payload_mass": float(payload_mass)})
