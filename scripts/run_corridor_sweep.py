"""Driver: full S1 SSO corridor sweep 185:200:1 with mc=2000 (user request).

Runs one azimuth at a time and prints a progress line per azimuth so the
background monitor can stream status. Results land in
experiments/corridors/<run_id>/ as usual.
"""

import sys
import time

import numpy as np

from eqls.corridors.sweep import run_sweep

t0 = time.perf_counter()
a0 = float(sys.argv[1]) if len(sys.argv) > 1 else 185.0
a1 = float(sys.argv[2]) if len(sys.argv) > 2 else 200.0
azimuths = np.arange(a0, a1 + 1e-9, 1.0)
res = None
verdicts_all = []

for az in azimuths:
    t1 = time.perf_counter()
    res = run_sweep(
        site_id="s1", vehicle_id="base500", orbit="sso500",
        azimuths=np.array([az]),
        coast_geojson="data/raw/ne_10m_coastline.geojson",
        population_geojson="data/raw/ne_10m_populated_places_simple.geojson",
        n_mc=2000, n_jobs=-1,
    )
    v = res["verdicts"][0]
    verdicts_all.append(v)
    print(
        f"az {v['azimuth_deg']:6.1f}: {v['verdict']:5s} "
        f"coast={v['min_coast_distance_km']:7.1f} km pop={v['min_population_distance_km']:7.1f} km "
        f"P_viol={v['violation_probability']:.4f} CI_hi={v['violation_prob_ci95_high']:.4f} "
        f"[{time.perf_counter()-t1:.0f} s]",
        flush=True,
    )

import json
from pathlib import Path

out = Path(f"experiments/corridors/full_sweep_s1_sso500_mc2000_{int(a0)}_{int(a1)}.json")
out.write_text(json.dumps({"azimuths": list(azimuths), "verdicts": verdicts_all}, indent=1))
print(f"DONE in {(time.perf_counter()-t0)/60:.1f} min -> {out}", flush=True)
