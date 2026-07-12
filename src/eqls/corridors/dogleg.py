"""Parametric dogleg analysis (H3).

A dogleg is a powered heading change of ``delta_psi`` executed at speed
``v``. At prefeasibility level the propellant cost is bounded by the
impulsive plane-change equivalent [E]:

    dv_dogleg = 2 * v * sin(delta_psi / 2)

(real launch doglegs spread the turn and pay somewhat less; the
impulsive bound is conservative and is labeled as such). The payload
impact is estimated through the stage-2 rocket equation. No
operationally precise turn profiles are computed (dual-use scope).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..constants import G0


@dataclass(frozen=True)
class DoglegResult:
    """Aggregated dogleg assessment."""

    heading_change_deg: float
    turn_speed_ms: float
    dv_penalty_ms: float
    payload_factor: float  # multiplicative payload retention [0-1] [E]
    within_budget: bool
    dv_budget_ms: float


def dogleg_penalty(
    heading_change_deg: float,
    turn_speed_ms: float,
    isp_s: float = 340.0,
    dv_budget_ms: float = 400.0,
) -> DoglegResult:
    """Assess a single parametric dogleg.

    Parameters
    ----------
    heading_change_deg : float
        Total heading change [deg].
    turn_speed_ms : float
        Vehicle speed at which the turn is executed [m/s]. Earlier/slower
        turns are cheaper but displace the ground track less.
    isp_s : float
        Upper-stage Isp used for the payload-impact estimate [s].
    dv_budget_ms : float
        H3 budget cap (400 m/s per the hypothesis).
    """
    dpsi = np.deg2rad(heading_change_deg)
    dv = 2.0 * turn_speed_ms * np.sin(dpsi / 2.0)
    payload_factor = float(np.exp(-dv / (isp_s * G0)))
    return DoglegResult(
        heading_change_deg=float(heading_change_deg),
        turn_speed_ms=float(turn_speed_ms),
        dv_penalty_ms=float(dv),
        payload_factor=payload_factor,
        within_budget=bool(dv <= dv_budget_ms),
        dv_budget_ms=float(dv_budget_ms),
    )


def sweep_doglegs(
    heading_changes_deg: np.ndarray,
    turn_speeds_ms: np.ndarray,
    isp_s: float = 340.0,
    dv_budget_ms: float = 400.0,
) -> list[DoglegResult]:
    """Grid sweep over heading change x turn speed for campaign C3."""
    return [
        dogleg_penalty(float(h), float(v), isp_s, dv_budget_ms)
        for h in np.atleast_1d(heading_changes_deg)
        for v in np.atleast_1d(turn_speeds_ms)
    ]
