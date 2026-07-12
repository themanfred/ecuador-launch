# Architecture / modeling decisions (ADR-style log)

## ADR-1: Simplified sidereal model (ECI x-axis = ECEF x-axis at t=0)
Absolute RAAN is epoch-relative. Adequate because all study questions
depend on relative geometry (site, azimuth, ground track), not absolute
celestial orientation. Documented in `coordinates.py`. [ASSUMPTION]

## ADR-2: Upper atmosphere policy
US76 exact to 86 km; above it, piecewise-exponential density (Vallado
Table 8-4) or zero, selected explicitly (`upper_atmosphere` in YAML).
No silent extrapolation.

## ADR-3: Constant mass-flow engine model
`mdot = T_vac/(Isp_vac g0)`; thrust and Isp interpolate together with
ambient pressure. Enforced by validator: T_sl/T_vac must equal
Isp_sl/Isp_vac.

## ADR-4: Open-loop guidance + optimizer, not closed-loop
Strict 3-DOF scope. Circular insertion is achieved by optimizing the
parametric profile (Nelder-Mead multi-start) per mission; residual
eccentricity ~0.04 is a *guidance-fidelity* limit, not an integrator
error, and mission YAMLs carry `tol_ecc: 0.05` with an [ASSUMPTION]
label. Real vehicles do closed-loop and reach ecc < 0.005.

## ADR-5: Energy-target cutoff
SECO fires on specific-orbital-energy match (terminal event), so the
achieved semi-major axis equals the target to integration tolerance;
residual propellant is the feasibility margin. `depletion` mode exists
for capability sweeps.

## ADR-6: Delta-v budget = projections onto the inertial velocity
Every loss term is the integral of one acceleration term projected on
v-hat, making the closure identity exact in the continuum. The residual
therefore measures sampling/integration error only (regression-tested
< 2 % of propulsive dv).

## ADR-7: Dual-use enforcement in code, not just docs
`published_trace()` raises on resolution < 0.1 deg; ellipse `published()`
rounds centers to 0.1 deg; Monte Carlo per-sample impacts live only in
internal experiment files.

## ADR-8: Discrepancies between sources
- Parent study Table 11.1 gives SSO total dv 9.15-9.75 km/s vs
  simulated ~9.7 km/s propulsive + rotation penalty: consistent within
  the stated ranges; no adjustment made.
- Parent study says SSO azimuth ~193 deg from S1; simulation refines to
  193.8 deg for i = 97.4 deg including rotation. YAML uses 193.8 with
  the study value noted [E].
- Parent study payload penalty east->SSO "15-25 %"; the frozen base500
  vehicle shows ~46 % (475 -> 254 kg) because payload fraction amplifies
  dv differences on a marginal vehicle. Recorded as a finding to test in
  campaign C1, not forced to match the study.

## ADR-9: S7 as fixed point
Platform drift/sea state not modeled in v1 (noted for v2), matching the
PRD open question.

## ADR-10: Performance target
Warm nominal run ~1.5-2 s at production tolerances on the reference
laptop; first run pays ~1-5 s of import/JIT overhead. RT2 is met only
warm; documented rather than met by relaxing tolerances.

## ADR-11: PRD statistical inconsistency for GREEN corridors
The PRD suggests N = 500 MC samples per corridor point with GREEN
requiring P(violation) < 1e-3 and Wilson CI95 upper < 3e-3. With k = 0
violations the Wilson upper bound at N = 500 is ~7.6e-3, so N = 500 can
never certify GREEN under its own CI rule; N >= ~1250 is required.
EQLS keeps both thresholds configurable and classifies such cases AMBER
(with the cause recorded) rather than silently relaxing the rule.

## ADR-12: Corridor MC counts free-flight drop dispersion, not casualty risk
The corridor Monte Carlo counts stage-1 drop points landing within the
clearance distance of coastlines/settlements under free-flight
dispersions. Real range safety terminates an off-nominal vehicle long
before its IIP reaches protected areas, so P(violation) here is a
conservative prefeasibility indicator of how much of the dispersion
ellipse encroaches on protected geography — NOT a casualty expectation.
Short-fall samples (underperforming stage 1) dropping near the Talara
coastal bulge (~4.6 S, 81.3 W) dominate violations on the S1 south
corridor. Documented in the H2 verdict.

## ADR-13: Launch danger area exclusion
At t=0 the IIP is the pad itself, so a literal "IIP >= 50 km from any
coast" rule flags every coastal site RED. IIP points within
launch_area_radius_km (default 15 km [ASSUMPTION]) of the pad are treated
as the controlled launch danger area and excluded from the downrange
clearance metric; the near-pad hazard zone is a separate siting matter.
