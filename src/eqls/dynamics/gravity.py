"""Point-mass + J2 gravity in ECI for EQLS.

Formulation: Vallado 4th ed., eq. 8-30 (J2 zonal acceleration in
Cartesian ECI). Valid for ascent + insertion analysis (<1e-4 relative
Delta-v error over <15 min flights per PRD). [D]
"""

from __future__ import annotations

import numpy as np

from ..constants import J2_EARTH, MU_EARTH, R_EARTH_EQ


def gravity_point_mass(r_eci: np.ndarray) -> np.ndarray:
    """Two-body gravitational acceleration [m/s^2] at ECI position ``r_eci`` [m]."""
    rn = np.linalg.norm(r_eci)
    return -MU_EARTH / rn**3 * r_eci


def gravity_j2(r_eci: np.ndarray) -> np.ndarray:
    """J2 perturbing acceleration [m/s^2] at ECI position ``r_eci`` [m].

    Notes
    -----
    Vallado eq. 8-30:

    .. math::
        a_x = -\\frac{3 J_2 \\mu R_e^2}{2 r^5} x (1 - 5 z^2/r^2)

    and analogous for y; z uses ``(3 - 5 z^2/r^2)``.
    """
    x, y, z = r_eci
    r2 = x * x + y * y + z * z
    r = np.sqrt(r2)
    k = -1.5 * J2_EARTH * MU_EARTH * R_EARTH_EQ**2 / r2**2 / r
    zr2 = 5.0 * z * z / r2
    return np.array([k * x * (1.0 - zr2), k * y * (1.0 - zr2), k * z * (3.0 - zr2)])


def gravity_total(r_eci: np.ndarray, include_j2: bool = True) -> np.ndarray:
    """Total gravitational acceleration [m/s^2]: point mass plus optional J2."""
    a = gravity_point_mass(r_eci)
    if include_j2:
        a = a + gravity_j2(r_eci)
    return a
