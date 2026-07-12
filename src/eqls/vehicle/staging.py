"""Stack mass bookkeeping across staging events."""

from __future__ import annotations

from .models import Vehicle


def dry_stack_mass(vehicle: Vehicle, stage_index: int, fairing_attached: bool) -> float:
    """Mass [kg] of the vehicle when stage ``stage_index`` has burned all
    its propellant but is still attached (depletion-event threshold)."""
    m = vehicle.stages[stage_index].dry_mass + vehicle.mass_above_stage(
        stage_index, fairing_attached=fairing_attached
    )
    return m


def stack_wet_mass(vehicle: Vehicle, stage_index: int, fairing_attached: bool) -> float:
    """Mass [kg] of the stack at ignition of stage ``stage_index``
    (that stage full, lower stages gone)."""
    return vehicle.stages[stage_index].wet_mass + vehicle.mass_above_stage(
        stage_index, fairing_attached=fairing_attached
    )
