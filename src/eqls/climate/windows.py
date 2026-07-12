"""Launch-window availability from weather commit criteria (H4).

Thresholds are configurable and labeled [ASSUMPTION] unless they come
from certified vehicle-specific limits — these do not, so results are
prefeasibility comparisons, not operational weather rules. Identical
criteria are applied to every site (H4 requirement).
"""

from __future__ import annotations

from dataclasses import dataclass, asdict

import numpy as np


@dataclass(frozen=True)
class CommitCriteria:
    """Homogeneous weather commit thresholds [ASSUMPTION] (PRD H4)."""

    max_surface_wind_ms: float = 15.0
    max_precip_mm_hr: float = 0.5
    max_cape_j_kg: float = 1000.0  # convective proxy for lightning risk
    max_cloud_cover: float = 0.9

    def as_dict(self) -> dict:
        d = asdict(self)
        d["label"] = "[ASSUMPTION] prefeasibility commit criteria, not certified limits"
        return d


def availability(
    wind_ms: np.ndarray,
    precip_mm_hr: np.ndarray,
    cape_j_kg: np.ndarray | None = None,
    cloud_cover: np.ndarray | None = None,
    criteria: CommitCriteria | None = None,
) -> dict:
    """Fraction of hourly samples satisfying all commit criteria.

    Parameters are aligned 1-D arrays of hourly values; None disables the
    corresponding criterion (recorded in the output).
    """
    c = criteria or CommitCriteria()
    ok = np.isfinite(wind_ms)
    go = wind_ms <= c.max_surface_wind_ms
    used = ["surface_wind"]
    go &= precip_mm_hr <= c.max_precip_mm_hr
    used.append("precipitation")
    if cape_j_kg is not None:
        go &= cape_j_kg <= c.max_cape_j_kg
        used.append("cape")
    if cloud_cover is not None:
        go &= cloud_cover <= c.max_cloud_cover
        used.append("cloud_cover")
    n = int(ok.sum())
    return {
        "n_hours": n,
        "go_fraction": float(np.mean(go[ok])) if n else float("nan"),
        "criteria": c.as_dict(),
        "criteria_used": used,
    }


def monthly_availability(times: np.ndarray, go_flags: np.ndarray) -> dict[int, float]:
    """GO fraction per calendar month from datetime64 array + boolean flags."""
    months = times.astype("datetime64[M]").astype(int) % 12 + 1
    return {
        int(mo): float(np.mean(go_flags[months == mo]))
        for mo in range(1, 13)
        if np.any(months == mo)
    }
