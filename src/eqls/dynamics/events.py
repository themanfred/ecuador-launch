"""Reusable solve_ivp event factories (terminal flags set explicitly).

The ascent propagator builds its own phase-specific events; these
factories are shared with the IIP ballistic propagation and tests.
"""

from __future__ import annotations

import numpy as np

from ..constants import MU_EARTH
from .forces import geodetic_altitude


def altitude_crossing_event(altitude: float, direction: int, terminal: bool):
    """Event: geodetic altitude crosses ``altitude`` [m] in ``direction``."""

    def ev(t, y):
        return geodetic_altitude(y[0:3], t) - altitude

    ev.terminal = terminal  # type: ignore[attr-defined]
    ev.direction = direction  # type: ignore[attr-defined]
    return ev


def mass_depletion_event(dry_mass: float):
    """Event: state mass reaches ``dry_mass`` [kg] (terminal, falling)."""

    def ev(t, y):
        return y[6] - dry_mass

    ev.terminal = True  # type: ignore[attr-defined]
    ev.direction = -1  # type: ignore[attr-defined]
    return ev


def specific_energy_event(energy_target: float):
    """Event: specific orbital energy reaches ``energy_target`` [J/kg] (terminal, rising)."""

    def ev(t, y):
        r, v = y[0:3], y[3:6]
        return 0.5 * np.dot(v, v) - MU_EARTH / np.linalg.norm(r) - energy_target

    ev.terminal = True  # type: ignore[attr-defined]
    ev.direction = 1  # type: ignore[attr-defined]
    return ev
