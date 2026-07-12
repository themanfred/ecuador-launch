"""Centralized physical constants for EQLS.

All values are SI unless stated otherwise. Every module MUST import
constants from here; do not redefine them locally.

Sources
-------
WGS-84 / gravity: NIMA TR8350.2; Vallado, *Fundamentals of Astrodynamics
and Applications*, 4th ed. US Standard Atmosphere 1976: NASA-TM-X-74335.

Labels: all values in this module are [D] (published reference data).
"""

from typing import Final

# --- Earth (WGS-84 + EGM-derived) ------------------------------------------
MU_EARTH: Final[float] = 3.986004418e14
"""Earth gravitational parameter GM [m^3/s^2]. WGS-84. [D]"""

R_EARTH_EQ: Final[float] = 6378137.0
"""Earth equatorial radius [m]. WGS-84 semi-major axis. [D]"""

FLATTENING: Final[float] = 1.0 / 298.257223563
"""Earth flattening f [-]. WGS-84. [D]"""

R_EARTH_POL: Final[float] = R_EARTH_EQ * (1.0 - FLATTENING)
"""Earth polar radius [m], derived from WGS-84 a and f. [D]"""

ECC2_EARTH: Final[float] = FLATTENING * (2.0 - FLATTENING)
"""First eccentricity squared e^2 of the WGS-84 ellipsoid [-]. [D]"""

J2_EARTH: Final[float] = 1.08262668e-3
"""Second zonal harmonic J2 [-]. Vallado 4th ed. [D]"""

OMEGA_EARTH: Final[float] = 7.2921159e-5
"""Earth rotation rate [rad/s] (inertial, sidereal). [D]"""

# --- Standard gravity / atmosphere reference --------------------------------
G0: Final[float] = 9.80665
"""Standard gravity [m/s^2], used in Isp <-> mass-flow conversion. [D]"""

P0_SEA_LEVEL: Final[float] = 101325.0
"""US Standard Atmosphere 1976 sea-level pressure [Pa]. [D]"""

T0_SEA_LEVEL: Final[float] = 288.15
"""US Standard Atmosphere 1976 sea-level temperature [K]. [D]"""

RHO0_SEA_LEVEL: Final[float] = 1.225
"""US Standard Atmosphere 1976 sea-level density [kg/m^3]. [D]"""

R_AIR: Final[float] = 287.053
"""Specific gas constant of dry air [J/(kg K)]. US76. [D]"""

GAMMA_AIR: Final[float] = 1.4
"""Ratio of specific heats of air [-]. [D]"""

R_ATMO_GEOPOT: Final[float] = 6356766.0
"""Effective Earth radius used by US76 for geometric->geopotential
altitude conversion [m]. NASA-TM-X-74335. [D]"""

# --- Convention notes --------------------------------------------------------
# * Internal frames: ECI (pseudo-inertial, z = rotation axis, x = ECEF x at
#   t=0, i.e. GMST(t0)=0 by convention — documented simplified sidereal
#   model, adequate for ascent trade studies) and ECEF (WGS-84).
# * Angles are radians everywhere inside src/eqls; degrees appear only at
#   YAML/CLI/report boundaries.
# * Altitude means geodetic altitude above the WGS-84 ellipsoid unless a
#   variable is explicitly named *_radius.
KARMAN_ALTITUDE: Final[float] = 100_000.0
"""Karman line convention [m]. Crossing it is NOT orbit. [D]"""
