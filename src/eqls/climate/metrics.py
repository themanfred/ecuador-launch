"""Site-vs-site climatic comparison metrics (H4, preliminary label).

H4 verdict input: annual availability difference S1 vs Kourou with a
bootstrap confidence interval. ERA5 reanalysis may not capture coastal
microclimate — every output carries the 'preliminary' label (PRD risk
register), and in-situ measurement is the stated remedy.
"""

from __future__ import annotations

import numpy as np


def compare_sites(
    go_flags_a: np.ndarray,
    go_flags_b: np.ndarray,
    n_bootstrap: int = 10_000,
    seed: int = 0,
    block_hours: int = 72,
) -> dict:
    """Availability difference (A - B) with a block-bootstrap 95 % CI.

    Weather is autocorrelated, so a naive i.i.d. bootstrap understates
    uncertainty; 72-hour blocks are used [ASSUMPTION].
    """
    rng = np.random.default_rng(seed)
    a = np.asarray(go_flags_a, dtype=float)
    b = np.asarray(go_flags_b, dtype=float)
    diff = float(np.mean(a) - np.mean(b))

    def block_means(x: np.ndarray) -> np.ndarray:
        nb = len(x) // block_hours
        return x[: nb * block_hours].reshape(nb, block_hours).mean(axis=1)

    ba, bb = block_means(a), block_means(b)
    diffs = np.empty(n_bootstrap)
    for i in range(n_bootstrap):
        diffs[i] = np.mean(rng.choice(ba, len(ba))) - np.mean(rng.choice(bb, len(bb)))
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {
        "availability_a": float(np.mean(a)),
        "availability_b": float(np.mean(b)),
        "difference": diff,
        "ci95": [float(lo), float(hi)],
        "label": "preliminary [ASSUMPTION]: ERA5 reanalysis, not in-situ measurement",
    }
