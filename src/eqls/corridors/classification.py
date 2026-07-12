"""GREEN / AMBER / RED corridor classification (prefeasibility rules).

Rules follow H2/H3 and configs/defaults.yaml. These are prefeasibility
criteria [ASSUMPTION] — real range-safety certification uses casualty
expectation with far stricter thresholds and millions of samples.
Unsafe azimuths are never silently removed: every azimuth in a sweep gets
a verdict plus recorded causes.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class CorridorRules:
    """Thresholds for corridor classification (see configs/defaults.yaml)."""

    min_coast_clearance_km: float = 50.0
    min_population_clearance_km: float = 50.0
    critical_phase_max_altitude_km: float = 100.0
    green_violation_prob_max: float = 1e-3
    green_violation_prob_ci_max: float = 3e-3
    launch_area_radius_km: float = 15.0
    """IIP points within this ground distance of the pad belong to the
    controlled launch danger area (evacuated/closed at launch) and are
    excluded from the downrange clearance metric [ASSUMPTION]. At t=0 the
    IIP *is* the pad, so a literal 50 km clearance rule would flag every
    coastal site RED; real range practice treats the near-pad hazard zone
    separately from the downrange corridor."""


@dataclass
class AzimuthVerdict:
    """Classification of one azimuth."""

    azimuth_deg: float
    verdict: str  # GREEN | AMBER | RED
    min_coast_distance_km: float
    min_population_distance_km: float
    violation_probability: float | None
    violation_prob_ci95_high: float | None
    causes: list[str] = field(default_factory=list)


def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score CI for a binomial proportion (used for P(violation))."""
    if n == 0:
        return 0.0, 1.0
    p = k / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return max(center - half, 0.0), min(center + half, 1.0)


def classify_azimuth(
    azimuth_deg: float,
    min_coast_km: float,
    min_pop_km: float,
    rules: CorridorRules,
    n_mc_violations: int | None = None,
    n_mc_samples: int | None = None,
    overflight_critical_phase: bool = False,
    data_uncertain: bool = False,
) -> AzimuthVerdict:
    """Classify one azimuth given nominal clearances and MC statistics.

    GREEN: all margins satisfied and (if MC ran) violation probability
    below threshold with CI upper bound below its cap.
    AMBER: nominal margins hold but MC is missing/marginal, or clearances
    within 25 % of the threshold, or data flagged uncertain.
    RED: nominal clearance below threshold, critical-phase overflight, or
    MC violation probability above cap.
    """
    causes: list[str] = []
    verdict = "GREEN"
    p_hat, ci_hi = None, None
    if overflight_critical_phase:
        verdict = "RED"
        causes.append("populated/territorial overflight during critical phase (<100 km)")
    if min_coast_km < rules.min_coast_clearance_km:
        verdict = "RED"
        causes.append(
            f"coast clearance {min_coast_km:.0f} km < {rules.min_coast_clearance_km:.0f} km"
        )
    if min_pop_km < rules.min_population_clearance_km:
        verdict = "RED"
        causes.append(
            f"population clearance {min_pop_km:.0f} km < {rules.min_population_clearance_km:.0f} km"
        )
    if n_mc_samples:
        k = int(n_mc_violations or 0)
        p_hat = k / n_mc_samples
        _, ci_hi = wilson_interval(k, n_mc_samples)
        if p_hat >= rules.green_violation_prob_max or ci_hi >= rules.green_violation_prob_ci_max:
            if verdict != "RED":
                verdict = "RED" if p_hat >= 10 * rules.green_violation_prob_max else "AMBER"
            causes.append(
                f"P(violation)={p_hat:.2e} (CI95 high {ci_hi:.2e}) vs GREEN limit "
                f"{rules.green_violation_prob_max:.0e}/{rules.green_violation_prob_ci_max:.0e}"
            )
    elif verdict == "GREEN":
        verdict = "AMBER"
        causes.append("no Monte Carlo dispersion analysis yet (nominal-only clearance)")
    if verdict == "GREEN":
        near = 1.25
        if (
            min_coast_km < near * rules.min_coast_clearance_km
            or min_pop_km < near * rules.min_population_clearance_km
        ):
            verdict = "AMBER"
            causes.append("clearance within 25 % of threshold (sensitive to assumptions)")
        if data_uncertain:
            verdict = "AMBER"
            causes.append("underlying geodata flagged uncertain")
    return AzimuthVerdict(
        azimuth_deg=azimuth_deg, verdict=verdict,
        min_coast_distance_km=float(min_coast_km),
        min_population_distance_km=float(min_pop_km),
        violation_probability=p_hat, violation_prob_ci95_high=ci_hi,
        causes=causes,
    )
