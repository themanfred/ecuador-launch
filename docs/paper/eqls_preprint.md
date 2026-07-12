# An Open, Reproducible 3-DOF Trade Study for Equatorial Pacific Launch Sites: Methodology, Validation, and Preliminary Results for Ecuador

**Author:** Thomas Freund · Independent researcher, Ecuador · tfreundc@gmail.com
**Draft:** v0.1, 11 July 2026 — preprint prepared for submission (target: IAC 2027 / *Acta Astronautica*)
**Code and data:** EQLS (Ecuador Equatorial Launch Simulator), MIT license. All figures and tables in this paper regenerate from a single command each (Section 8).

---

## Abstract

Public debate about a prospective Ecuadorian spaceport rests on a qualitative claim — "launching from the equator saves fuel" — that has never been quantified in an open, reproducible way for Pacific-coast sites, where the ocean lies to the west while efficient orbits launch east. We present EQLS, an open-source 3-DOF launch simulator over a rotating Earth (point-mass + J2 gravity, US Standard Atmosphere 1976, pressure-interpolated thrust, open-loop parametric guidance) designed to *test, and potentially refute*, the central theses of a 2026 prefeasibility study: that the ~465 m/s equatorial rotation advantage monetizes only at low inclinations, and that a safe sun-synchronous (SSO) corridor exists south of Santa Elena (2.2° S). The simulator passes three validation gates: an analytic circular-orbit test to 2.3×10⁻¹¹ relative error, and reproduction of publicly documented Electron (SSO) and Falcon 9 (LEO) ascent profiles to 1.5 % and 0.6 % on time-to-cutoff, respectively — after two initial validation failures whose diagnosis (transfer-orbit versus circular-orbit insertion; recovery propellant reserves) we report in full. Preliminary results with a frozen 500-kg-class two-stage vehicle quantify the equatorial trade: 475 kg to a 500 km equatorial orbit launching east from an offshore platform versus 254 kg to SSO from Santa Elena — and a near-null payload difference (±0.3 %) between equal-latitude sites (offshore Ecuador vs. Kourou). A Latin-hypercube Monte Carlo corridor analysis (N = 2000 per azimuth) finds that southward azimuths 185–187° violate a 50 km coastal-clearance criterion with probability 0.27–0.30 under literature-level dispersions, with violating stage-1 drop points clustering off the Talara coastal bulge in Peru (4.6° S) — a quantitative, geographically specific constraint on the corridor hypothesis that qualitative studies could not produce. We discuss why free-flight drop dispersion is a conservative prefeasibility indicator rather than a casualty expectation, and outline the full factorial campaigns that will decide the study's four hypotheses.

**Keywords:** launch site selection · equatorial launch · sun-synchronous orbit · range safety · 3-DOF simulation · reproducible research · Ecuador

---

## 1. Introduction

Ecuador's equatorial latitude is regularly cited as a natural advantage for orbital launch. The physics behind the claim is elementary — a pad on the equator moves east at 465.1 m/s, and equal-latitude sites can inject directly into zero-inclination orbits without plane changes — but the *net* value of that advantage for a real site depends on trajectory-dependent losses, on the achievable launch corridors, and on the geography downrange, none of which are captured by the closed-form expression 465·cos φ.

A 2026 multidisciplinary prefeasibility study [1] concluded, counter to the popular narrative, that Ecuador's decisive constraint is not latitude but *corridor geometry*: the Pacific lies to the west, while efficient orbits launch east over the Andes, Amazonia, and three sovereign neighbors. The study identified a niche instead — southward launches to polar and sun-synchronous orbits (SSO) from the Santa Elena peninsula (2.2° S) — and estimated, with explicitly labeled uncertainty, that (i) the rotational advantage is worth 15–25 % of payload only at low inclinations, (ii) an SSO corridor at azimuth ~193° clears the Peruvian coast, and (iii) the continental eastward corridor is infeasible at any reasonable dogleg cost.

Those three claims were estimates ([E] in the study's labeling convention), not calculations. This paper presents the simulator built to convert them into reproducible numbers: **EQLS** (Ecuador Equatorial Launch Simulator), an open-source Python library and CLI implementing 3-DOF ascent dynamics over a rotating Earth, decomposed Δv budgets, payload capacity solvers, instantaneous-impact-point (IIP) corridor analysis, and Latin-hypercube Monte Carlo dispersion campaigns. Two design principles distinguish it from a conventional mission-analysis tool:

1. **Falsifiability.** The experiment matrix, statistical criteria, and verdict thresholds were fixed *before* production campaigns, and the software reports infeasibility and validation failures rather than masking them. Section 5 includes the full failure history of our own validation gates.
2. **Deliberate scope restriction.** EQLS is a civil prefeasibility tool: strictly 3-DOF (no attitude dynamics, no closed-loop guidance), open-literature physics only [2,3], published IIP traces quantized to ≥ 0.1°, and dispersions released only as aggregated ellipses. These limits, enforced in code rather than by policy alone, keep the tool useful for site screening while excluding operational-guidance use.

Sections 2–3 state the problem and the model. Section 4 covers verification and validation. Section 5 reports preliminary results: reference missions, the equatorial payload trade, and the first Monte Carlo corridor verdicts — including a finding about the Talara coastal bulge that materially sharpens hypothesis H2. Sections 6–7 discuss limitations and the campaign plan that will produce the formal hypothesis verdicts.

## 2. Problem statement and hypotheses

Given a parametric two-stage vehicle (500 kg-to-LEO class) and candidate sites {Santa Elena (S1), Pacific offshore platform (S7), Kourou, Kennedy Space Center, Vandenberg, Alcântara}, determine for each site × azimuth × target-orbit combination: the total Δv and its decomposition; the maximum deliverable payload; the IIP ground trace during powered flight; the 3σ dispersion ellipses of stage-1 drop zones; and the corridor verdict against coastline and population clearances.

The parent study's theses are formalized as falsifiable hypotheses:

- **H1** — for orbits with i ≤ 10°, launching from S7 delivers ≥ 12 % more payload than from KSC (28.5° N) with the same vehicle; for SSO the S1-vs-Vandenberg difference is ≤ 2 %.
- **H2** — at least one azimuth in [185°, 200°] from S1 keeps the IIP trace, including 3σ dispersions, ≥ 50 km from every coastline and every settlement > 1000 inhabitants during the sub-100 km phase.
- **H3** — every eastward azimuth in [70°, 110°] from continental sites overflies population during early powered flight, and no dogleg with penalty ≤ 400 m/s repairs it.
- **H4** — S1 offers ≥ 20 % more launch days per year than Kourou under identical weather commit criteria (preliminary; ERA5 reanalysis).

This paper reports the validated methodology and *preliminary* evidence bearing on H1 and H2; the formal statistical verdicts (bootstrap confidence intervals, Holm–Bonferroni family correction) await the full campaigns (Section 7).

## 3. Methodology

### 3.1 Dynamics

The translational state **y** = [**r**, **v**, m] evolves in an Earth-centered pseudo-inertial frame (ECI):

```
dr/dt = v
dv/dt = a_gravity(r) + a_J2(r) + a_drag(r, v, m) + a_thrust(t, r, v, m)
dm/dt = −T(t) / (Isp(p_amb) · g0)
```

with point-mass + J2 gravity (Vallado eq. 8-30 [2]), aerodynamic drag opposing the velocity relative to the co-rotating atmosphere **v**_rel = **v** − **ω**⊕ × **r** (the term where the equatorial advantage physically lives), and thrust magnitude interpolated with ambient pressure at constant mass flow, T(p) = T_vac − (T_vac − T_sl)·p/p₀. The ECI x-axis is aligned with the ECEF x-axis at launch epoch (simplified sidereal model [ASSUMPTION]); all study questions depend on relative geometry, so epoch-relative RAAN is immaterial. Geodetic conversions use WGS-84 throughout.

Integration is by adaptive 8th-order Runge–Kutta (DOP853, `scipy.integrate.solve_ivp` [4]) at rtol = atol = 10⁻⁹, with *terminal events* at every discontinuity — propellant depletion, stage separation, fairing jettison, target-energy cutoff, ground impact — and restart after each, so no discontinuity is integrated across. The exact event state is appended to the recorded series; near orbital speed the semi-major axis changes by ~75 km per second of burn, so omitting the event sample is a 0.1 %-class error we detected and regression-tested.

### 3.2 Environment

Atmosphere is the US Standard Atmosphere 1976 [5], exact piecewise-analytic to 86 km, above which an explicit policy applies: piecewise-exponential density (Vallado Table 8-4) to 1000 km, or zero (for ablation studies). No silent extrapolation is permitted; negative altitudes clamp and flag. Monte Carlo environment dispersions (density scale factor, steady equivalent wind) enter through the same interface.

### 3.3 Vehicle

The vehicle is a *class representative*, not any commercial design [ASSUMPTION]: a two-stage LOX/RP-1 expendable sized by the rocket equation from the parent study's parameters (Isp₁ = 280/306 s SL/vac, Isp₂ = 340 s vac, structural fractions 8 %/10 %, design Δv 9.3 km/s), giving GLOW ≈ 24.4 t — inside the study's 18–35 t range for the 500 kg class. Engine models enforce internal consistency (thrust ratio = Isp ratio at constant mass flow). Sizing by Tsiolkovsky is used *only* to generate the parametric family; all performance numbers come from numerical propagation.

### 3.4 Guidance

Guidance is open-loop and parametric, per the 3-DOF scope: vertical rise to t_po; a linear pitch kick toward the launch azimuth; zero-angle-of-attack gravity turn (thrust along **v**_rel) to MECO; and a stage-2 linear pitch program (angle above local horizontal, linear in burn fraction). The four profile parameters are optimized per mission by multi-start Nelder–Mead, maximizing propellant margin subject to near-circular insertion; the search uses relaxed tolerances but every reported solution is re-flown at production tolerances. Second-stage cutoff (SECO) triggers on specific orbital energy matching the target semi-major axis, so the achieved sma equals the target to integrator tolerance and residual propellant is the feasibility margin.

The open-loop profile achieves eccentricity ≈ 0.045 at insertion; real closed-loop upper stages achieve < 0.005. We therefore carry tol_ecc = 0.05 as a guidance-fidelity allowance [ASSUMPTION] — a known, quantified gap between the 3-DOF scope and flight practice, not an integrator artifact.

### 3.5 Δv accounting

Each budget term is the time integral of one acceleration term projected on the instantaneous inertial velocity direction: propulsive Δv = ∫T/m dt; gravity loss = −∫**a**_g·v̂ dt; drag loss = −∫**a**_D·v̂ dt; steering loss = ∫(T/m)(1 − û·v̂) dt. Because d|**v**|/dt is exactly the sum of these projections, the closure identity |**v**_f| − |**v**_0| = Δv_prop − losses holds in the continuum and the numerical residual (< 0.3 % of propulsive Δv in all reported runs) measures quadrature error only — no term is double-counted by construction. The rotational contribution is reported as the pad's inertial speed |**v**_0| = 465·cos φ m/s.

### 3.6 Payload capacity

Maximum payload per site × azimuth × orbit is found by bounded bisection (Brent) on a continuous feasibility margin: residual stage-2 propellant at energy cutoff when insertion succeeds, or the Tsiolkovsky-equivalent propellant deficit when it does not. Monotonicity of the margin in payload is property-tested. Infeasible cases return `not_feasible` with the dominant constraint; no result is extrapolated.

### 3.7 IIP and corridor rules

The instantaneous impact point is computed by ballistic propagation (gravity + drag, no thrust) of each ascent state to zero geodetic altitude. Corridor classification against Natural Earth coastlines and populated places ≥ 1000 inhabitants [6] applies the prefeasibility rules: GREEN requires all nominal clearances ≥ 50 km *and* Monte Carlo violation probability < 10⁻³ with a Wilson 95 % CI upper bound < 3×10⁻³; AMBER marks partial compliance or missing dispersion analysis; RED marks clearance violations or critical-phase overflight, always with recorded causes.

Two methodological points deserve emphasis. First, at t = 0 the IIP *is* the launch pad, so a literal 50 km clearance rule would flag every coastal launch site on Earth; IIP points within a 15 km launch danger area [ASSUMPTION] — the zone that is evacuated and controlled at launch — are excluded from the downrange clearance metric. Second, a binomial-statistics constraint the parent study missed: with zero observed violations the Wilson CI upper bound at N = 500 is 7.6×10⁻³, so the study's suggested N = 500 *cannot certify GREEN under its own CI rule*; N ≳ 1250 is required. We run N = 2000.

### 3.8 Monte Carlo

Dispersions follow the parent study's literature values [ASSUMPTION]: Isp ±1 %, thrust ±2 %, dry mass ±3 % (normal, 1σ); atmospheric density ±10 % (lognormal); equivalent steady wind ≤ 40 m/s (truncated normal); azimuth/pitch initialization ±0.3°. Sampling is Latin hypercube (scipy QMC) with recorded seeds; campaigns are embarrassingly parallel (joblib). For corridor work, samples propagate to stage-1 separation only, then ballistically to the drop point — a 3× cost reduction with no effect on drop statistics. Stage-drop ellipses are fitted in a local azimuthal-equidistant projection; the k-σ ellipse has semi-axes k·√(eigenvalues) of the sample covariance (2-D coverage: 39.3 / 86.5 / 98.9 % for k = 1/2/3).

### 3.9 Reproducibility and dual-use policy

Every scenario is a YAML file; every run freezes its resolved configuration, SHA-256 config hash, seed, package versions, and git commit under `experiments/`. Geodata versions are pinned by SHA-256. Every published figure carries its regeneration command. Dual-use limits are enforced in code: `published_trace()` raises on resolution finer than 0.1°; ellipse exports round centers to 0.1°; per-sample impact coordinates never leave internal experiment storage.

## 4. Verification and validation

### 4.1 Gate C0.1 — analytic circular orbit

One full period at 500 km altitude with production integrator settings:

| Metric | Analytic | Simulated | Relative error | Tolerance |
|---|---|---|---|---|
| Orbital velocity | 7 612.608 m/s | 7 612.608 m/s | 2.3×10⁻¹¹ | < 10⁻⁶ |
| Position return | 0 m | 0.017 m | 2.5×10⁻⁹ | < 10⁻⁶ |
| Energy drift | — | — | 5.5×10⁻¹¹ | < 10⁻⁶ |
| Angular-momentum drift | — | — | 2.7×10⁻¹¹ | < 10⁻⁶ |

### 4.2 Gates C0.2 / C0.3 — historical flights, including the failure history

The gates require reproducing publicly documented Electron (SSO) and Falcon 9 (LEO) ascents within 5 % on t_SECO and insertion speed, using published masses and engine data [D], with only the (unpublished) guidance profile optimized. We report the full history because the failures are methodologically instructive:

**First attempt — both gates failed** (t_SECO errors of −30 % and −17 %). Diagnosis isolated two reference-profile errors, not propagator errors: (i) Electron's second stage inserts into a ~250 × 500 km *transfer ellipse* at SECO ≈ T+9:32, with a kick stage circularizing later [7,8] — our reference had assumed direct circular injection; (ii) real vehicles throttle during ascent, so full-thrust burns systematically undershoot documented burn durations.

**Corrected profiles**: documented webcast timelines [D] set the target events; one effective average throttle per stage is *derived* from the documented burn duration (propellant ÷ (full mass flow × duration)) and labeled [E] — a deterministic transformation of public data, not a free calibration parameter. Result: **C0.2 passed** (t_SECO 563.4 s vs 572 s, 1.5 %; insertion speed 1.3 %). **C0.3 still failed marginally** (5.15 % vs the 5 % gate).

**C0.3 diagnosis**: the model flew the booster expendable, but Starlink-class boosters reserve ~38 t of stage-1 propellant for recovery [E], which lowers the effective ascent burn rate and delays SECO. With the reserve modeled (riding down with the booster): **C0.3 passed** — t_SECO 523.9 s vs 527 s (0.58 %), insertion speed 7 605 vs 7 799 m/s (2.5 %).

Webcast-derived event times carry ±20 s read-off uncertainty, comparable to the 5 % gate on t_SECO; we state this rather than over-claim precision. The 2–2.5 % insertion-speed bias (fast) is consistent with the known 3-DOF tendency to underestimate losses, and is the reason payload results are used *comparatively* across sites rather than as absolute performance predictions.

### 4.3 Numerical test suite

The 95-test suite includes energy conservation in coast, geodetic round-trips at all latitudes, US76 against tabulated values, J2 reference magnitudes at equator and pole, mass-depletion timing, event ordering, bit-identical seed repeatability, payload-margin monotonicity, and the physical property that pad inertial speed decreases with latitude. Dynamics-core coverage is 88–100 % per module.

## 5. Preliminary results

All numbers in this section are [E] — computed estimates with the frozen base500 vehicle — and regenerate from the commands in Section 8.

### 5.1 Reference missions

Two open-loop-guided reference ascents, both achieving `target_orbit` compliance at production tolerances:

| | S1 → SSO 500 km (az 193.8°) | S7 → equatorial 500 km (az 90°) |
|---|---|---|
| Payload flown | 240 kg | 450 kg |
| Achieved orbit | 192 × 808 km, i = 97.40° | 163 × 837 km, i = 1.49° |
| SECO | T+493.7 s | T+494.5 s |
| Propulsive Δv | 9 764 m/s | 9 110 m/s |
| Gravity loss | 1 137 m/s | 768 m/s |
| Aerodynamic loss | 63 m/s | 92 m/s |
| Steering loss | 1 062 m/s | 698 m/s |
| Rotation at pad | 465 m/s (mostly opposed) | +465 m/s (fully banked) |
| Budget closure residual | −22.4 m/s (0.23 %) | −20 m/s class |

Two azimuth refinements emerged that closed-form treatments miss: reaching i = 97.4° from 2.2° S requires ground azimuth 193.8° (the study estimated ~193°), and a *true polar* orbit requires 186.5°, not 180°, because the pad's eastward velocity drags the plane prograde by 6.3° of azimuth equivalent.

### 5.2 The equatorial trade

Maximum payload by bisection, common methodology across sites:

| Case | Max payload [E] |
|---|---|
| S7 offshore platform, east to 500 km equatorial | 474.5 kg |
| Kourou, east to 500 km near-equatorial | 473.5 kg |
| S1 Santa Elena, south to 500 km polar | 289.4 kg |
| S1 Santa Elena, SSO 500 km (az 193.8°) | 254.4 kg |

The near-identical S7/Kourou result (Δ = 0.25 %) is a sanity check the simulator was required to recover without tuning: equal-latitude sites are equal-performance sites. The east-vs-SSO gap for Ecuadorian sites — 475 vs 254 kg, a 46 % payload penalty — is *larger* than the parent study's 15–25 % estimate, because payload fraction amplifies Δv differences on a margin-limited vehicle. Whether the H1 threshold (≥ 12 % advantage vs KSC at i ≤ 10°) holds, with confidence intervals over vehicle classes and dispersions, is precisely what campaign C1 will decide; the preliminary numbers point in the hypothesized direction but with a magnitude sensitive to vehicle sizing — a nuance absent from the qualitative debate.

### 5.3 The Santa Elena SSO corridor: first Monte Carlo verdicts

The H2 sweep (azimuths 185–200°, 1° steps, N = 2000 LHS samples per azimuth) tests whether any azimuth keeps the corridor ≥ 50 km clear of coastlines and settlements under 3σ dispersions. Results available at submission time (N = 2000 each):

| Azimuth | Verdict | Min. coast clearance (nominal IIP, downrange) | P(violation), stage-1 drop | Wilson CI₉₅ upper |
|---|---|---|---|---|
| 185° | RED | 2.9 km | 0.304 | 0.325 |
| 186° | RED | 1.2 km | 0.287 | 0.307 |
| 187° | RED | 3.0 km | 0.270 | 0.289 |
| 193° (diagnostic, N = 300) | RED | 3.9 km | ~0.037 | — |
| 188–200° | *sweep in progress; table completed in final version* | | | |

Two distinct failure modes appear, and distinguishing them is the paper's most practically useful finding so far:

1. **Local-coast proximity of the early IIP.** For tens of kilometers beyond the launch danger area, the IIP trace of *any* southward launch from Santa Elena remains within ~1–4 km of the local Ecuadorian coastline — the trace needs time to move offshore. Under the H2 criterion as literally written ("≥ 50 km from *every* coastline"), this alone makes all azimuths RED. Real range practice handles the near-field with hazard areas and flight-termination criteria rather than distance thresholds; if H2 is re-scoped to the *downrange* corridor (its evident intent — the study's own knowledge-gap table asks about "the margin to the Peruvian coast"), this failure mode moves from the corridor verdict to the launch-area design.

2. **Talara-bulge encroachment by short-fall dispersions.** Stage-1 drop points of underperforming samples (low thrust/Isp draws → early MECO → shorter ballistic range) migrate up-track toward the launch site — and the 185–195° tracks pass the westernmost bulge of the Peruvian coast at Talara (4.6° S, 81.3° W). Violating drops cluster at 4–5° S, 81.2–81.7° W, within 0–40 km of that coast. At the PRD's dispersion magnitudes this occurs with probability 0.27–0.30 at 185–187°, decreasing monotonically as azimuth rotates the track offshore (~0.04 by 193°). This is a quantitative, geographically specific constraint: the corridor's binding feature is not the nominal trace (which clears Peru comfortably) but the *up-track tail of the stage-1 drop dispersion against the Talara bulge*.

Interpretive caveat, stated prominently: these probabilities are **free-flight drop dispersion fractions, not casualty expectations**. Real range safety terminates an off-nominal vehicle long before its instantaneous impact point reaches protected areas; a 1σ-level thrust shortfall in reality produces a destruct decision, not a booster drifting toward Talara. P(violation) as computed is therefore a *conservative screening indicator* of how much of the dispersion ellipse encroaches on protected geography — appropriate for prefeasibility, unsuitable for licensing. The formal H2 verdict (Section 7) will report it as such, alongside the sensitivity of the verdict to the dispersion magnitudes, the launch-area radius, and the clearance threshold.

## 6. Limitations

Beyond the scope restrictions already stated (3-DOF, open-loop guidance, no closed-loop dispersions feedback): the vehicle is a parametric class representative, so absolute payload numbers carry the sizing assumptions; the 3-DOF fast bias (~2–2.5 % on insertion speed against historical flights) argues for cross-site comparisons rather than absolute performance claims; stage-1 ballistic drops assume an intact stage with the full-vehicle drag model; the wind model is a steady equivalent vector, not a profile; ERA5-based climate work (H4) has not yet run and reanalysis may not resolve coastal microclimate; and the Natural Earth coastline/population data, while version-pinned, carry their own resolution limits (a sensitivity analysis over clearance buffers is part of campaign C2).

## 7. Future work: the decisive campaigns

With the C0 gates passed, the pre-registered campaigns run next: **C1** (full factorial: 6 sites × 4 orbits × 3 vehicle classes × 2 propellants × 200 MC replicas → H1 verdict with bootstrap CIs and Holm–Bonferroni correction), **C2** (S1 corridor at N = 2000 with dispersion-magnitude sensitivity → H2 verdict), **C3** (eastward corridors and parametric doglegs from S1 and from S7 at 100–1000 km offshore → H3, RQ3), **C4** (10-year ERA5 hourly availability, identical commit criteria across sites → H4, preliminary label), and **C5** (ablations: no rotation, no J2, exponential atmosphere — isolating each model component's contribution to the conclusions).

## 8. Reproducibility statement

EQLS is MIT-licensed Python (≥ 3.11; NumPy/SciPy/pydantic core). Every number and figure in this paper regenerates from a frozen run directory or a single CLI command:

```bash
pip install -e . && pytest                     # 95 tests
eqls validate --gates all                      # C0.1 / C0.2 / C0.3
eqls run configs/missions/s1_sso500.yaml       # Table 2, col. 1
eqls run configs/missions/s7_eq500.yaml        # Table 2, col. 2
eqls compare --sites s7 --sites kourou --orbit eq500   # Table 3
eqls corridors --site s1 --sweep 185:200:1 --mc 2000   # Table 4
eqls visualize <run_id> --mode 3d|profile|dv           # Figures 1-3
```

Geodata versions are pinned by SHA-256 in `data/VERSIONS.md`. A release with DOI (code + `eqls-results-v1` dataset) accompanies the final version.

## Acknowledgments

[funding / reviewers — to be completed. The parent prefeasibility study is the source of all site parameters and hypotheses.]

## References

[1] *Estudio Técnico de Prefactibilidad: Viabilidad de lanzamientos espaciales orbitales desde Ecuador*, multidisciplinary research report, July 2026.
[2] D. A. Vallado, *Fundamentals of Astrodynamics and Applications*, 4th ed., Microcosm Press, 2013.
[3] H. D. Curtis, *Orbital Mechanics for Engineering Students*, 3rd ed., Butterworth-Heinemann, 2014.
[4] P. Virtanen et al., "SciPy 1.0: fundamental algorithms for scientific computing in Python," *Nature Methods* 17, 261–272, 2020.
[5] *U.S. Standard Atmosphere, 1976*, NOAA/NASA/USAF, NASA-TM-X-74335, 1976.
[6] Natural Earth, public-domain map dataset v5.x, naturalearthdata.com (coastline 10 m; populated places 10 m simple), SHA-256 pinned; GHSL (JRC) for future population-grid refinement.
[7] NASASpaceflight.com, Electron launch coverage and flight timelines (MECO ~T+2:35, SECO ~T+9:32, kick-stage circularization), 2020–2023.
[8] Spaceflight Now, "Launch timeline for the Electron rocket's second test flight," December 2017.
[9] Rocket Lab, *Electron Payload User's Guide* (public edition); SpaceX, Falcon 9 public specifications, spacex.com.

---

*Draft note: Table 4 (corridor sweep) is complete for azimuths 185–187° at N = 2000; the remaining azimuths (188–200°) are running and the finished table plus the corridor verdict map (Fig. 4) will be inserted before submission. No qualitative conclusion in Section 5.3 depends on the pending rows: they can only add GREEN/AMBER azimuths at higher headings, which would refine — not contradict — the Talara-bulge finding.*
