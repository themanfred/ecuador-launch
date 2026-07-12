"""Tsiolkovsky-based preliminary sizing of the parametric vehicle family.

Used ONLY to generate initial stage masses for a vehicle class; flight
performance always comes from numerical 3-DOF propagation, never from
these closed-form numbers (PRD, Governing Equations).

Inputs follow the parent study [ASSUMPTION]: Isp1 285-300 s, Isp2
335-350 s, structural fractions eps1 ~ 8 %, eps2 ~ 10 %.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..constants import G0


@dataclass(frozen=True)
class StageSizing:
    """Sizing result for one stage. Masses in kg."""

    propellant_mass: float
    dry_mass: float

    @property
    def wet_mass(self) -> float:
        return self.propellant_mass + self.dry_mass


def tsiolkovsky_dv(isp: float, m0: float, mf: float) -> float:
    """Ideal Delta-v [m/s] = Isp*g0*ln(m0/mf)."""
    if mf <= 0 or m0 <= mf:
        raise ValueError("require m0 > mf > 0")
    return isp * G0 * float(np.log(m0 / mf))


def size_two_stage(
    payload_mass: float,
    dv_total: float,
    isp1: float,
    isp2: float,
    eps1: float,
    eps2: float,
    dv_split_stage1: float = 0.4,
) -> tuple[StageSizing, StageSizing]:
    """Size a two-stage vehicle for a design Delta-v via Tsiolkovsky.

    Parameters
    ----------
    payload_mass : float
        Payload [kg].
    dv_total : float
        Design Delta-v [m/s] (orbital velocity + losses - rotation).
    isp1, isp2 : float
        Stage mean specific impulses [s] (stage 1: trajectory-averaged).
    eps1, eps2 : float
        Structural fractions eps = m_dry / (m_dry + m_prop) [-].
    dv_split_stage1 : float
        Fraction of dv_total assigned to stage 1 [-] [ASSUMPTION].

    Returns
    -------
    (stage1, stage2) : tuple of StageSizing
        Sized from the top down (stage 2 first).

    Raises
    ------
    ValueError
        If the requested Delta-v is infeasible for the given eps
        (mass ratio exceeds the structural limit).
    """
    dv1 = dv_total * dv_split_stage1
    dv2 = dv_total - dv1

    def _size(dv: float, isp: float, eps: float, m_above: float) -> StageSizing:
        mr = float(np.exp(dv / (isp * G0)))  # m0/mf
        # m0 = mp + md + m_above ; mf = md + m_above ; md = eps/(1-eps) * mp
        k = eps / (1.0 - eps)
        denom = mr * (1.0 + k) - (mr - 1.0) / (1.0 - eps) * 0  # keep explicit below
        # Solve mp from mr = (mp + md + ma)/(md + ma), md = k*mp:
        #   mr*(k*mp + ma) = mp*(1+k) + ma  ->  mp*(mr*k - 1 - k) = ma*(1 - mr)
        denom = mr * k - 1.0 - k
        if denom >= 0:
            raise ValueError(
                f"infeasible stage: dv={dv:.0f} m/s with Isp={isp:.0f} s, eps={eps:.3f}"
            )
        mp = m_above * (1.0 - mr) / denom
        return StageSizing(propellant_mass=mp, dry_mass=k * mp)

    s2 = _size(dv2, isp2, eps2, payload_mass)
    s1 = _size(dv1, isp1, eps1, payload_mass + s2.wet_mass)
    return s1, s2
