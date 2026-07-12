# Validation (C0 gates)

## C0.1 — Analytic circular orbit (PASS)

`eqls validate --gates c0.1` propagates one full period at 500 km with
production integrator settings.

| Metric | Analytic | Simulated | Rel. error | Gate |
|---|---|---|---|---|
| Velocity [m/s] | 7 612.608 | 7 612.608 | 2.3e-11 | < 1e-6 PASS |
| Position return [m] | 0 | 0.017 | 2.5e-9 | < 1e-6 PASS |
| Energy drift | — | — | 5.5e-11 | < 1e-6 PASS |
| Angular momentum drift | — | — | 2.7e-11 | < 1e-6 PASS |

## C0.2 / C0.3 — Historical flights (Electron SSO, Falcon 9 LEO)

Run with `eqls validate --gates all`. Reference data and their
provenance live in `src/eqls/validation/flights.py`:

- **[D]** GLOW, engine thrust/Isp, stage masses where published
  (Rocket Lab payload user guide, SpaceX website/press kits).
- **[ASSUMPTION]** parameters not published (exact prop loads, fairing
  jettison altitude, interstage timing, expendable-profile assumption
  for F9). These were NOT calibrated to force agreement.
- The open-loop guidance profile is optimized per flight (no
  manufacturer publishes guidance): the gate metrics (t_SECO, insertion
  speed) are profile-shape-sensitive, so this is the fair comparison.
- Webcast-derived t_SECO readings carry ~ +-30 s uncertainty; the 5 %
  gate (27 s on 540 s) is of the same order — treat marginal passes and
  failures accordingly (sensitivity note in the gate report).

Current status: see `experiments/validation/gates_c02_c03.json`
(machine-generated, never hand-edited).

### Result history (2026-07-11)

1. **First attempt — both FAILED** (t_SECO -30 % / -17 %). Root cause
   isolated: reference-profile mismatch, not propagator physics —
   (a) Electron's stage 2 inserts into a ~250 x 500 km *transfer*
   ellipse at SECO ~T+9:32 (kick stage circularizes later); comparing
   against direct circular-500 injection was a category error;
   (b) real vehicles throttle, so full-thrust burns undershoot the
   documented burn durations.
2. **Corrected profiles** (documented timelines [D]; one effective
   average throttle per stage derived from documented burn durations
   [E]): **C0.2 Electron PASS** — t_SECO 563.4 s vs 572 s (1.5 %),
   v_insertion 7 726 vs 7 826 m/s (1.3 %). **C0.3 Falcon 9 FAIL,
   marginal** — t_SECO 499.9 s vs 527 s (5.15 % vs 5 % gate), v 2.5 %.
3. **C0.3 diagnosis:** the model flew an expendable booster; Starlink
   boosters reserve ~38 t of stage-1 propellant for recovery, which
   lowers the effective ascent burn rate and delays SECO. With the
   reserve modeled (rides down with the booster) [E]: **C0.3 PASS** —
   t_SECO 523.9 s vs 527 s (0.58 %), v_insertion 7 605 vs 7 799 m/s
   (2.5 %).

### Final status (2026-07-11): C0.1 PASS, C0.2 PASS, C0.3 PASS.
Campaigns C1-C5 are unblocked.

## Failure protocol (PRD Phase S)

If a gate fails: stop campaigns; isolate the error source; add a
regression test; fix; re-run; record the failure history in this file
(as done above).
