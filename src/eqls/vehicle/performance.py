"""Guidance-profile optimization and maximum-payload solver.

The ascent guidance is open-loop (strict 3-DOF scope), so reaching a
*circular* target orbit is a parameter-search problem over the profile
(pitch-over time, kick angle, upper-stage pitch program). This module
provides:

- :func:`optimize_guidance` — Nelder-Mead (multi-start) over the profile
  parameters, maximizing propellant margin subject to near-circular
  insertion. Coarser integrator tolerances are used *during the search
  only*; the returned solution is always re-flown at production
  tolerances.
- :func:`max_payload` — bounded bisection (``scipy.optimize.brentq``)
  on payload mass, using a continuous feasibility margin (residual
  propellant if inserted; Tsiolkovsky-equivalent deficit if not).

Infeasible cases are reported as such (``feasible=False``); no result is
invented.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import brentq, minimize

from ..config import MissionConfig
from ..constants import G0, MU_EARTH
from ..dynamics.propagator import AscentPropagator, Trajectory
from ..mission.orbit_targets import rv_to_elements
from .models import Vehicle

_SEARCH_RTOL = 1e-7
_SEARCH_DT = 5.0


@dataclass
class GuidanceSolution:
    """Result of a guidance optimization."""

    params: dict
    objective: float
    inserted: bool
    perigee_alt_km: float
    apogee_alt_km: float
    inclination_deg: float
    propellant_margin_kg: float
    n_evaluations: int
    history: list = field(default_factory=list)


def _flight_margin(mission: MissionConfig, traj: Trajectory) -> tuple[float, dict]:
    """Continuous feasibility margin [kg of propellant].

    Positive: residual stage-2 propellant at insertion cutoff.
    Negative: propellant-equivalent of the energy deficit at depletion
    (via Tsiolkovsky on the final mass and stage-2 vacuum Isp).
    """
    veh = mission.vehicle
    s2 = veh.stages[-1]
    detail: dict = {"status": traj.status}
    if traj.status == "inserted" and traj.insertion_state is not None:
        r, v, _ = traj.insertion_state
        el = rv_to_elements(r, v)
        m_dry_stack = s2.dry_mass + veh.payload_mass  # fairing assumed jettisoned
        margin = float(traj.mass[-1] - m_dry_stack)
        detail.update(
            perigee_alt_km=el.perigee_altitude / 1e3,
            apogee_alt_km=el.apogee_altitude / 1e3,
            inclination_deg=float(np.rad2deg(el.inc)),
            eccentricity=el.ecc,
        )
        return margin, detail
    # depleted / impact: energy deficit -> equivalent propellant
    if len(traj.t) == 0:
        return -1e6, detail
    r, v = traj.r_eci[-1], traj.v_eci[-1]
    rn = float(np.linalg.norm(r))
    eps = 0.5 * float(np.dot(v, v)) - MU_EARTH / rn
    a_t = mission.target_orbit.altitude + 6378137.0
    eps_t = -MU_EARTH / (2.0 * a_t)
    v_need = np.sqrt(max(2.0 * (eps_t + MU_EARTH / rn), 0.0))
    dv_deficit = max(v_need - float(np.linalg.norm(v)), 0.0)
    m_f = float(traj.mass[-1])
    dm = m_f * (np.exp(dv_deficit / (s2.engine.isp_vac * G0)) - 1.0)
    detail.update(dv_deficit_ms=dv_deficit)
    return -float(dm), detail


def _objective(mission: MissionConfig, traj: Trajectory, ecc_weight: float = 2000.0) -> float:
    """Scalar objective (minimize): -margin + eccentricity penalty."""
    margin, detail = _flight_margin(mission, traj)
    pen = 0.0
    if traj.status == "inserted":
        pen = ecc_weight * float(detail.get("eccentricity", 1.0))
    return -margin + pen


def _fly_with_params(mission: MissionConfig, x: np.ndarray, fast: bool) -> Trajectory:
    m = mission.model_copy(deep=True)
    m.guidance.pitchover_time_s = float(np.clip(x[0], 2.0, 60.0))
    m.guidance.pitch_kick_deg = float(np.clip(x[1], 0.05, 20.0))
    m.guidance.stage2_pitch0_deg = float(np.clip(x[2], -10.0, 60.0))
    m.guidance.stage2_pitch1_deg = float(np.clip(x[3], -10.0, 60.0))
    if fast:
        m.simulation.rtol = _SEARCH_RTOL
        m.simulation.atol = _SEARCH_RTOL
        m.simulation.sample_dt_s = _SEARCH_DT
    return AscentPropagator(m).fly()


def optimize_guidance(
    mission: MissionConfig,
    n_starts: int = 4,
    maxiter: int = 120,
    seed: int | None = None,
    ecc_weight: float = 2000.0,
) -> GuidanceSolution:
    """Optimize the open-loop guidance profile for one mission.

    Multi-start Nelder-Mead over ``(pitchover_time_s, pitch_kick_deg,
    stage2_pitch0_deg, stage2_pitch1_deg)``. Deterministic given ``seed``.
    """
    rng = np.random.default_rng(mission.seed if seed is None else seed)
    g = mission.guidance
    x0_base = np.array(
        [g.pitchover_time_s, g.pitch_kick_deg, g.stage2_pitch0_deg, g.stage2_pitch1_deg]
    )
    starts = [x0_base]
    for _ in range(n_starts - 1):
        starts.append(
            x0_base * rng.uniform(0.6, 1.4, size=4)
            + np.array([0.0, rng.uniform(-0.5, 2.0), rng.uniform(-8, 8), rng.uniform(-4, 4)])
        )
    n_eval = 0
    best_x, best_f = None, np.inf

    def fun(x):
        nonlocal n_eval
        n_eval += 1
        try:
            traj = _fly_with_params(mission, x, fast=True)
        except RuntimeError:
            return 1e9
        return _objective(mission, traj, ecc_weight=ecc_weight)

    for x0 in starts:
        res = minimize(
            fun, x0, method="Nelder-Mead",
            options={"maxiter": maxiter, "xatol": 0.02, "fatol": 0.5},
        )
        if res.fun < best_f:
            best_f, best_x = float(res.fun), res.x.copy()

    # confirm at production tolerances
    traj = _fly_with_params(mission, best_x, fast=False)
    margin, detail = _flight_margin(mission, traj)
    return GuidanceSolution(
        params={
            "pitchover_time_s": float(np.clip(best_x[0], 2.0, 60.0)),
            "pitch_kick_deg": float(np.clip(best_x[1], 0.05, 20.0)),
            "stage2_pitch0_deg": float(np.clip(best_x[2], -10.0, 60.0)),
            "stage2_pitch1_deg": float(np.clip(best_x[3], -10.0, 60.0)),
        },
        objective=best_f,
        inserted=traj.status == "inserted",
        perigee_alt_km=float(detail.get("perigee_alt_km", np.nan)),
        apogee_alt_km=float(detail.get("apogee_alt_km", np.nan)),
        inclination_deg=float(detail.get("inclination_deg", np.nan)),
        propellant_margin_kg=margin,
        n_evaluations=n_eval,
    )


@dataclass
class PayloadSolution:
    """Result of the maximum-payload search."""

    feasible: bool
    max_payload_kg: float
    margin_at_solution_kg: float
    dominant_constraint: str
    history: list = field(default_factory=list)


def max_payload(
    mission: MissionConfig,
    payload_bounds: tuple[float, float] = (1.0, 5000.0),
    reoptimize_guidance: bool = False,
    xtol: float = 1.0,
) -> PayloadSolution:
    """Maximum payload [kg] for a mission via bisection on the margin.

    The guidance profile is held fixed (from the mission YAML, ideally
    pre-optimized) unless ``reoptimize_guidance`` — re-tuning per payload
    is more accurate but ~50x slower. The margin function is monotonically
    decreasing in payload, so ``brentq`` on it is well-posed.
    """
    history: list = []

    def margin_of(payload: float) -> float:
        m = mission.model_copy(deep=True)
        m.vehicle = mission.vehicle.with_payload(payload)
        if reoptimize_guidance:
            sol = optimize_guidance(m)
            for k, v in sol.params.items():
                setattr(m.guidance, k, v)
        m.simulation.rtol = _SEARCH_RTOL
        m.simulation.atol = _SEARCH_RTOL
        m.simulation.sample_dt_s = _SEARCH_DT
        traj = AscentPropagator(m).fly()
        margin, _ = _flight_margin(m, traj)
        history.append({"payload_kg": payload, "margin_kg": margin, "status": traj.status})
        return margin

    lo, hi = payload_bounds
    m_lo = margin_of(lo)
    if m_lo <= 0.0:
        return PayloadSolution(
            feasible=False, max_payload_kg=0.0, margin_at_solution_kg=m_lo,
            dominant_constraint="insufficient energy even at minimum payload "
            "(vehicle cannot reach the target orbit with this guidance profile)",
            history=history,
        )
    m_hi = margin_of(hi)
    if m_hi > 0.0:
        return PayloadSolution(
            feasible=True, max_payload_kg=hi, margin_at_solution_kg=m_hi,
            dominant_constraint=f"upper search bound {hi} kg reached (raise payload_bounds)",
            history=history,
        )
    p_star = brentq(margin_of, lo, hi, xtol=xtol)
    return PayloadSolution(
        feasible=True, max_payload_kg=float(p_star),
        margin_at_solution_kg=margin_of(float(p_star)),
        dominant_constraint="propellant depletion at target energy",
        history=history,
    )
