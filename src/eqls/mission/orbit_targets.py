"""Classical orbital elements and orbital-success classification.

Success is defined by configurable tolerances on the achieved osculating
elements — never by merely crossing 100 km (project rule). The ladder of
outcomes distinguishes: reached_space < suborbital < orbital insertion <
stable orbit < target compliance.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..config import OrbitTargetConfig
from ..constants import KARMAN_ALTITUDE, MU_EARTH, R_EARTH_EQ


@dataclass(frozen=True)
class OrbitalElements:
    """Osculating classical orbital elements (SI, radians)."""

    sma: float  # semi-major axis [m]
    ecc: float
    inc: float  # [rad]
    raan: float  # [rad] (relative to launch-epoch x-axis; see coordinates docstring)
    argp: float  # [rad]
    true_anomaly: float  # [rad]
    specific_energy: float  # [J/kg]

    @property
    def perigee_altitude(self) -> float:
        """Perigee geodetic-equivalent altitude [m] above the equatorial radius."""
        return self.sma * (1.0 - self.ecc) - R_EARTH_EQ

    @property
    def apogee_altitude(self) -> float:
        """Apogee altitude [m] above the equatorial radius."""
        return self.sma * (1.0 + self.ecc) - R_EARTH_EQ

    @property
    def period(self) -> float:
        """Orbital period [s] (elliptic only)."""
        if self.sma <= 0:
            return float("nan")
        return 2.0 * np.pi * np.sqrt(self.sma**3 / MU_EARTH)


def rv_to_elements(r: np.ndarray, v: np.ndarray) -> OrbitalElements:
    """Convert an ECI state vector to classical orbital elements.

    Standard algorithm (Vallado, Algorithm 9). Handles near-circular and
    near-equatorial cases by conventional angle substitutions.
    """
    rn = np.linalg.norm(r)
    vn = np.linalg.norm(v)
    h = np.cross(r, v)
    hn = np.linalg.norm(h)
    n_vec = np.cross([0.0, 0.0, 1.0], h)
    nn = np.linalg.norm(n_vec)
    e_vec = ((vn**2 - MU_EARTH / rn) * r - np.dot(r, v) * v) / MU_EARTH
    ecc = float(np.linalg.norm(e_vec))
    energy = 0.5 * vn**2 - MU_EARTH / rn
    sma = float("inf") if abs(energy) < 1e-12 else -MU_EARTH / (2.0 * energy)
    inc = float(np.arccos(np.clip(h[2] / hn, -1.0, 1.0)))
    small = 1e-10
    if nn > small:
        raan = float(np.arccos(np.clip(n_vec[0] / nn, -1.0, 1.0)))
        if n_vec[1] < 0:
            raan = 2 * np.pi - raan
    else:
        raan = 0.0
    if nn > small and ecc > small:
        argp = float(np.arccos(np.clip(np.dot(n_vec, e_vec) / (nn * ecc), -1.0, 1.0)))
        if e_vec[2] < 0:
            argp = 2 * np.pi - argp
    else:
        argp = 0.0
    if ecc > small:
        ta = float(np.arccos(np.clip(np.dot(e_vec, r) / (ecc * rn), -1.0, 1.0)))
        if np.dot(r, v) < 0:
            ta = 2 * np.pi - ta
    else:
        ta = 0.0
    return OrbitalElements(float(sma), ecc, inc, raan, argp, ta, float(energy))


def classify_outcome(
    elements: OrbitalElements | None,
    max_altitude: float,
    target: OrbitTargetConfig,
    status: str,
) -> dict:
    """Classify a flight outcome against the mission target.

    Returns
    -------
    dict
        Keys: ``outcome`` (one of ``no_flight | suborbital | reached_space |
        orbital_insertion | stable_orbit | target_orbit``), ``reasons`` (list
        of human-readable strings), plus achieved-vs-target numbers.
    """
    reasons: list[str] = []
    out: dict = {"outcome": "no_flight", "reasons": reasons}
    if elements is None:
        if max_altitude >= KARMAN_ALTITUDE:
            out["outcome"] = "reached_space"
            reasons.append("crossed 100 km but no insertion state (reaching space is not orbit)")
        elif status == "impact":
            out["outcome"] = "suborbital"
            reasons.append("ballistic impact before insertion")
        return out
    perigee_km = elements.perigee_altitude / 1000.0
    sma_err_km = abs(elements.sma - (R_EARTH_EQ + target.altitude)) / 1000.0
    out.update(
        achieved_sma_km=elements.sma / 1000.0,
        achieved_ecc=elements.ecc,
        achieved_inc_deg=float(np.rad2deg(elements.inc)),
        perigee_alt_km=perigee_km,
        apogee_alt_km=elements.apogee_altitude / 1000.0,
        sma_error_km=sma_err_km,
    )
    if elements.ecc >= 1.0 or elements.sma <= 0:
        out["outcome"] = "suborbital"
        reasons.append("open (hyperbolic/parabolic) trajectory")
        return out
    if perigee_km * 1000.0 + R_EARTH_EQ <= R_EARTH_EQ:
        out["outcome"] = "suborbital"
        reasons.append(f"perigee below surface ({perigee_km:.0f} km)")
        return out
    out["outcome"] = "orbital_insertion"
    if perigee_km >= target.min_perigee_km:
        out["outcome"] = "stable_orbit"
    else:
        reasons.append(
            f"perigee {perigee_km:.0f} km below stability floor {target.min_perigee_km:.0f} km"
        )
        return out
    ok_sma = sma_err_km <= target.tol_sma_km
    ok_ecc = elements.ecc <= target.tol_ecc
    ok_inc = True
    if target.inclination is not None:
        inc_err = abs(np.rad2deg(elements.inc) - target.inclination_deg)
        ok_inc = inc_err <= target.tol_inclination_deg
        out["inclination_error_deg"] = float(inc_err)
    if ok_sma and ok_inc and ok_ecc:
        out["outcome"] = "target_orbit"
    else:
        if not ok_sma:
            reasons.append(f"sma error {sma_err_km:.1f} km > tol {target.tol_sma_km} km")
        if not ok_inc:
            reasons.append("inclination outside tolerance")
        if not ok_ecc:
            reasons.append(f"eccentricity {elements.ecc:.4f} > tol {target.tol_ecc}")
    return out
