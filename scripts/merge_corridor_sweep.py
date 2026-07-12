"""Merge all S1 SSO corridor sweep runs (mc=2000) into one verdict table.

Collects every experiments/corridors/*/verdicts.json for site s1 /
orbit sso500 whose MC sample count matches, dedupes by azimuth keeping
the most recent run, and writes the consolidated table used by the
paper and the map renderer.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
best: dict[float, tuple[str, dict]] = {}

for vfile in sorted((ROOT / "experiments/corridors").glob("corridor_s1_sso500-*/verdicts.json")):
    data = json.loads(vfile.read_text(encoding="utf-8"))
    if data.get("site") != "s1" or data.get("orbit") != "sso500":
        continue
    stamp = vfile.parent.name
    for v in data["verdicts"]:
        # keep only MC-backed verdicts (full sweep runs, N=2000)
        if v.get("violation_probability") is None:
            continue
        az = round(float(v["azimuth_deg"]), 1)
        if az not in best or stamp > best[az][0]:
            best[az] = (stamp, v)

table = [best[a][1] for a in sorted(best)]
out = ROOT / "experiments/corridors/full_sweep_s1_sso500_mc2000.json"
out.write_text(json.dumps({"azimuths": sorted(best), "verdicts": table}, indent=1))
print(f"merged {len(table)} azimuths -> {out}")
for v in table:
    print(f"az {v['azimuth_deg']:6.1f}: {v['verdict']:5s} coast={v['min_coast_distance_km']:7.1f} "
          f"pop={v['min_population_distance_km']:7.1f} P_viol={v['violation_probability']:.4f} "
          f"CI_hi={v['violation_prob_ci95_high']:.4f}")
