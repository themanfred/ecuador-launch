"""Latin Hypercube sampling of the dispersion space.

Distributions follow the PRD [ASSUMPTION, literature values]:
Isp +-1 % (normal), thrust +-2 % (normal), dry mass +-3 % (normal),
atmospheric density +-10 % (lognormal), equivalent max-q wind +-40 m/s
(truncated normal), azimuth/pitch error +-0.3 deg (normal).

The quoted numbers are 1-sigma. Sampling uses scipy.stats.qmc
LatinHypercube with a recorded seed for full reproducibility.
"""

from __future__ import annotations

from dataclasses import dataclass, fields

import numpy as np
from scipy import stats
from scipy.stats import qmc


@dataclass(frozen=True)
class DispersionSample:
    """One multiplicative/additive perturbation set (all deltas vs nominal)."""

    isp_factor: float = 1.0
    thrust_factor: float = 1.0
    dry_mass_factor: float = 1.0
    density_factor: float = 1.0
    wind_east_ms: float = 0.0  # equivalent steady wind [m/s] [ASSUMPTION]
    wind_north_ms: float = 0.0
    azimuth_error_rad: float = 0.0
    pitch_error_rad: float = 0.0


@dataclass(frozen=True)
class DispersionSpec:
    """1-sigma dispersion magnitudes (see configs/defaults.yaml)."""

    isp_rel_sigma: float = 0.01
    thrust_rel_sigma: float = 0.02
    dry_mass_rel_sigma: float = 0.03
    density_rel_sigma: float = 0.10
    wind_max_q_ms: float = 40.0
    azimuth_error_deg: float = 0.3
    pitch_error_deg: float = 0.3


def lhs_samples(spec: DispersionSpec, n: int, seed: int) -> list[DispersionSample]:
    """Draw ``n`` LHS dispersion samples (deterministic in ``seed``).

    Notes
    -----
    - Normal marginals via inverse CDF on the LHS unit cube.
    - Density is lognormal: ``exp(N(0, sigma))`` so the median is nominal.
    - Wind is a truncated normal (|w| <= 3 sigma) split into E/N
      components by a uniform direction.
    """
    dim = 7  # isp, thrust, dry, density, wind_mag, wind_dir, az/pitch shared draws -> use 8
    sampler = qmc.LatinHypercube(d=8, seed=seed)
    u = sampler.random(n)
    eps = 1e-12
    u = np.clip(u, eps, 1 - eps)
    z = stats.norm.ppf(u)
    out: list[DispersionSample] = []
    trunc = stats.truncnorm(-3, 3)
    wind_mag = trunc.ppf(u[:, 4]) * spec.wind_max_q_ms / 3.0
    wind_dir = 2 * np.pi * u[:, 5]
    for i in range(n):
        out.append(
            DispersionSample(
                isp_factor=float(1.0 + spec.isp_rel_sigma * z[i, 0]),
                thrust_factor=float(1.0 + spec.thrust_rel_sigma * z[i, 1]),
                dry_mass_factor=float(1.0 + spec.dry_mass_rel_sigma * z[i, 2]),
                density_factor=float(np.exp(spec.density_rel_sigma * z[i, 3])),
                wind_east_ms=float(wind_mag[i] * np.sin(wind_dir[i])),
                wind_north_ms=float(wind_mag[i] * np.cos(wind_dir[i])),
                azimuth_error_rad=float(np.deg2rad(spec.azimuth_error_deg) * z[i, 6]),
                pitch_error_rad=float(np.deg2rad(spec.pitch_error_deg) * z[i, 7]),
            )
        )
    return out
