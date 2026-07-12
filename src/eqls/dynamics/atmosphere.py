"""US Standard Atmosphere 1976 for EQLS.

Implements the exact piecewise-analytic US76 model from 0 to 86 km
geometric altitude (7 layers on geopotential altitude) [D], and a
documented policy for higher altitudes:

``upper_policy="vallado_exponential"`` (default)
    Piecewise exponential density from Vallado 4th ed. Table 8-4
    (86-1000 km) [D]. Pressure and temperature are not defined there;
    pressure is reported as 0.0 and temperature as the 86-km value.
    Adequate for drag work during ascent/IIP at prefeasibility level.
``upper_policy="zero"``
    Density = 0 above 86 km. Use for ablation studies.

No silent extrapolation: altitudes above 1000 km return zero density;
negative altitudes are clamped to 0 m and flagged via ``clamped``.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..constants import G0, GAMMA_AIR, R_AIR, R_ATMO_GEOPOT

# US76 layer base geopotential altitudes [m'], lapse rates [K/m'], base temps [K],
# base pressures [Pa]. NASA-TM-X-74335 Table 4. [D]
_HB = np.array([0.0, 11000.0, 20000.0, 32000.0, 47000.0, 51000.0, 71000.0, 84852.0])
_LB = np.array([-0.0065, 0.0, 0.001, 0.0028, 0.0, -0.0028, -0.002])
_TB = np.array([288.15, 216.65, 216.65, 228.65, 270.65, 270.65, 214.65])
_PB = np.array(
    [101325.0, 22632.06, 5474.889, 868.0187, 110.9063, 66.93887, 3.956420]
)

# Vallado 4th ed. Table 8-4: base altitude [km], nominal density [kg/m^3],
# scale height [km]. [D]
_VALLADO_H0 = np.array(
    [86, 100, 110, 120, 130, 140, 150, 180, 200, 250, 300, 350, 400, 450,
     500, 600, 700, 800, 900, 1000], dtype=float,
)
_VALLADO_RHO0 = np.array(
    [6.958e-6, 5.297e-7, 9.661e-8, 2.438e-8, 8.484e-9, 3.845e-9, 2.070e-9,
     5.464e-10, 2.789e-10, 7.248e-11, 2.418e-11, 9.518e-12, 3.725e-12,
     1.585e-12, 6.967e-13, 1.454e-13, 3.614e-14, 1.170e-14, 5.245e-15,
     3.019e-15],
)
_VALLADO_H_SCALE = np.array(
    [8.382, 5.877, 7.263, 9.473, 12.636, 16.149, 22.523, 29.740, 37.105,
     45.546, 53.628, 53.298, 58.515, 60.828, 63.822, 71.835, 88.667,
     124.64, 181.05, 268.00],
)


@dataclass(frozen=True)
class AtmosphereState:
    """Atmospheric state at one altitude. SI units."""

    density: float  # [kg/m^3]
    pressure: float  # [Pa]
    temperature: float  # [K]
    speed_of_sound: float  # [m/s]
    clamped: bool = False  # True if altitude was outside the model domain


class USStandardAtmosphere1976:
    """US Standard Atmosphere 1976 with explicit upper-altitude policy.

    Parameters
    ----------
    upper_policy : {"vallado_exponential", "zero"}
        Behavior for 86 km < h <= 1000 km (see module docstring).
    """

    MAX_ALT_US76 = 86_000.0  # geometric [m]
    MAX_ALT_UPPER = 1_000_000.0  # geometric [m]

    def __init__(self, upper_policy: str = "vallado_exponential", density_scale: float = 1.0) -> None:
        if upper_policy not in ("vallado_exponential", "zero"):
            raise ValueError(f"unknown upper_policy: {upper_policy!r}")
        if density_scale <= 0:
            raise ValueError("density_scale must be > 0")
        self.upper_policy = upper_policy
        self.density_scale = density_scale

    def at(self, altitude: float) -> AtmosphereState:
        """Evaluate the atmosphere at a geodetic altitude [m]."""
        clamped = False
        if altitude < 0.0:
            altitude, clamped = 0.0, True
        if altitude <= self.MAX_ALT_US76:
            rho, p, temp = self._us76_lower(altitude)
            a = float(np.sqrt(GAMMA_AIR * R_AIR * temp))
            return AtmosphereState(rho * self.density_scale, p, temp, a, clamped)
        t86 = 186.87  # kinetic temperature at 86 km [K] [D]
        a86 = float(np.sqrt(GAMMA_AIR * R_AIR * t86))
        if altitude > self.MAX_ALT_UPPER or self.upper_policy == "zero":
            return AtmosphereState(0.0, 0.0, t86, a86, clamped)
        h_km = altitude / 1000.0
        i = int(np.searchsorted(_VALLADO_H0, h_km, side="right") - 1)
        i = min(max(i, 0), len(_VALLADO_H0) - 1)
        rho = float(
            _VALLADO_RHO0[i] * np.exp(-(h_km - _VALLADO_H0[i]) / _VALLADO_H_SCALE[i])
        )
        return AtmosphereState(rho * self.density_scale, 0.0, t86, a86, clamped)

    @staticmethod
    def _us76_lower(altitude: float) -> tuple[float, float, float]:
        """Exact US76 0-86 km: returns (rho [kg/m^3], p [Pa], T [K])."""
        # geometric -> geopotential altitude
        h = R_ATMO_GEOPOT * altitude / (R_ATMO_GEOPOT + altitude)
        i = int(np.searchsorted(_HB, h, side="right") - 1)
        i = min(max(i, 0), 6)
        dh = h - _HB[i]
        lb, tb, pb = _LB[i], _TB[i], _PB[i]
        if abs(lb) < 1e-12:
            temp = tb
            p = pb * np.exp(-G0 * dh / (R_AIR * tb))
        else:
            temp = tb + lb * dh
            p = pb * (tb / temp) ** (G0 / (R_AIR * lb))
        rho = p / (R_AIR * temp)
        return float(rho), float(p), float(temp)
