"""Phased 3-DOF ascent propagator over a rotating Earth (ECI).

State vector ``y = [x, y, z, vx, vy, vz, m]`` (SI). Integration with
``scipy.integrate.solve_ivp`` (DOP853, rtol=atol=1e-9 by default), with
explicit terminal events at every discontinuity (depletion, staging,
fairing jettison, insertion, impact); integration restarts after each so
no discontinuity is crossed silently.

Flight phases (open-loop, see ``dynamics.guidance``):
``stage1_vertical -> stage1_ascent -> separation_coast -> stage2_burn
[-> post_insertion_coast]``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.integrate import solve_ivp

from ..config import MissionConfig
from ..constants import KARMAN_ALTITUDE, MU_EARTH, R_EARTH_EQ
from ..coordinates import (
    ecef_to_geodetic,
    eci_to_ecef,
    flight_path_angle,
    launch_site_state_eci,
    velocity_relative_to_atmosphere,
)
from ..vehicle.models import Stage, Vehicle
from ..vehicle.staging import dry_stack_mass
from .atmosphere import USStandardAtmosphere1976
from .forces import drag_acceleration, dynamic_pressure, geodetic_altitude, mach_number
from .gravity import gravity_total
from .events import mass_depletion_event, specific_energy_event
from . import guidance as gd

_IMPACT_FLOOR = -1.0  # [m] geodetic altitude treated as ground impact


@dataclass
class PhaseSamples:
    """Recorded samples of one integration phase."""

    name: str
    stage_index: int  # -1 for unpowered
    t: np.ndarray
    y: np.ndarray  # shape (7, n)
    end_reason: str


@dataclass
class Trajectory:
    """Full ascent time history with derived quantities (SI, ECI + geodetic)."""

    t: np.ndarray
    r_eci: np.ndarray  # (n, 3)
    v_eci: np.ndarray  # (n, 3)
    mass: np.ndarray
    phase: list[str]
    stage: np.ndarray  # int, -1 unpowered
    # derived
    lat: np.ndarray  # [rad]
    lon: np.ndarray  # [rad]
    alt: np.ndarray  # [m]
    v_inertial: np.ndarray  # [m/s]
    v_rel: np.ndarray  # [m/s]
    q_dyn: np.ndarray  # [Pa]
    mach: np.ndarray
    gamma: np.ndarray  # inertial flight-path angle [rad]
    a_thrust: np.ndarray  # (n, 3) [m/s^2]
    a_drag: np.ndarray  # (n, 3)
    a_gravity: np.ndarray  # (n, 3)
    events: dict[str, float] = field(default_factory=dict)
    status: str = "unknown"
    notes: list[str] = field(default_factory=list)

    @property
    def insertion_state(self) -> tuple[np.ndarray, np.ndarray, float] | None:
        """(r, v, t) at SECO if an insertion cutoff happened, else None."""
        if "seco" not in self.events:
            return None
        i = int(np.searchsorted(self.t, self.events["seco"]))
        i = min(i, len(self.t) - 1)
        return self.r_eci[i], self.v_eci[i], float(self.t[i])


class AscentPropagator:
    """Fly one mission configuration; returns a :class:`Trajectory`."""

    def __init__(self, mission: MissionConfig) -> None:
        self.mission = mission
        self.sim = mission.simulation
        self.atmo = USStandardAtmosphere1976(
            self.sim.upper_atmosphere, density_scale=self.sim.density_scale
        )
        a_t = R_EARTH_EQ + mission.target_orbit.altitude
        self.energy_target = -MU_EARTH / (2.0 * a_t)
        # steady equivalent wind (MC dispersion), ENU at the launch site,
        # frozen at t=0 [ASSUMPTION: uniform over the ascent region]
        self.wind_eci: np.ndarray | None = None
        if self.sim.wind_east_ms or self.sim.wind_north_ms:
            from ..coordinates import enu_basis

            enu = enu_basis(mission.site.latitude, mission.site.longitude)
            self.wind_eci = (
                self.sim.wind_east_ms * enu[0] + self.sim.wind_north_ms * enu[1]
            )

    # ------------------------------------------------------------------ RHS
    def _make_rhs(self, stage: Stage | None, guidance_fn, vehicle: Vehicle):
        sim, atmo, drag_model = self.sim, self.atmo, vehicle.drag

        def rhs(t: float, y: np.ndarray) -> np.ndarray:
            r, v, m = y[0:3], y[3:6], max(y[6], 1.0)
            a = gravity_total(r, include_j2=sim.include_j2)
            alt = geodetic_altitude(r, t)
            state = atmo.at(alt)
            if sim.include_drag and state.density > 0.0:
                cd = drag_model.cd(mach_number(r, v, state))
                a = a + drag_acceleration(
                    r, v, m, state, cd, drag_model.frontal_area,
                    rotating_atmosphere=sim.include_earth_rotation,
                    wind_eci=self.wind_eci,
                )
            dm = 0.0
            if stage is not None:
                thrust = (
                    stage.engine.thrust_at_pressure(state.pressure)
                    * stage.n_engines
                    * stage.throttle
                )
                a = a + thrust / m * guidance_fn(t, r, v)
                dm = -stage.engine.mass_flow * stage.n_engines * stage.throttle
            return np.concatenate([v, a, [dm]])

        return rhs

    # --------------------------------------------------------------- events
    # built from eqls.dynamics.events factories (closures carry the
    # terminal/direction attributes reliably)

    # ----------------------------------------------------------------- fly
    def fly(self, vehicle: Vehicle | None = None, stop_after_separation: bool = False) -> Trajectory:
        """Propagate the full ascent. Returns the trajectory with status in
        {"inserted", "depleted_before_target", "impact", "timeout",
        "stage1_only"}.

        Parameters
        ----------
        stop_after_separation : bool
            End the propagation at stage-1 separation (status
            ``stage1_only``). Used by corridor Monte Carlo, where only the
            stage-1 drop state matters — ~3x faster than a full ascent.
        """
        m = self.mission
        veh = vehicle if vehicle is not None else m.vehicle
        site, gdc, sim = m.site, m.guidance, m.simulation

        if sim.include_earth_rotation:
            r0, v0 = launch_site_state_eci(site.latitude, site.longitude, site.altitude_m)
        else:  # ablation C5a: non-rotating Earth
            from ..coordinates import geodetic_to_ecef

            r0 = geodetic_to_ecef(site.latitude, site.longitude, site.altitude_m)
            v0 = np.zeros(3)

        phases: list[PhaseSamples] = []
        events: dict[str, float] = {"liftoff": 0.0}
        notes: list[str] = []
        fairing_attached = veh.fairing_mass > 0.0
        t_now, t_max = 0.0, sim.max_time_s
        y_now = np.concatenate([r0, v0, [veh.glow]])
        status = "timeout"

        def run_phase(name, stage_idx, guidance_fn, t_end, extra_events, y0, t0):
            """One solve_ivp leg with fairing-jettison auto-restart."""
            nonlocal fairing_attached
            stage = veh.stages[stage_idx] if stage_idx >= 0 else None
            legs, reason = [], "time_end"
            while True:
                from .events import altitude_crossing_event

                ev_list = [
                    altitude_crossing_event(_IMPACT_FLOOR, direction=-1, terminal=True),
                    altitude_crossing_event(KARMAN_ALTITUDE, direction=1, terminal=False),
                ]
                ev_names = ["impact", "karman"]
                if fairing_attached:
                    ev_list.append(
                        altitude_crossing_event(
                            veh.fairing_jettison_altitude, direction=1, terminal=True
                        )
                    )
                    ev_names.append("fairing")
                for nm, ev in extra_events:
                    ev_list.append(ev)
                    ev_names.append(nm)
                if t_end - t0 <= 1e-9:
                    reason = "time_end"
                    break
                t_eval = np.arange(t0, t_end, sim.sample_dt_s)
                if len(t_eval) == 0 or t_eval[-1] < t_end:
                    t_eval = np.append(t_eval, t_end)
                sol = solve_ivp(
                    self._make_rhs(stage, guidance_fn, veh),
                    (t0, t_end),
                    y0,
                    method="DOP853",
                    rtol=sim.rtol,
                    atol=sim.atol,
                    events=ev_list,
                    t_eval=t_eval,
                    dense_output=False,
                )
                if not sol.success:
                    raise RuntimeError(f"integration failed in phase {name}: {sol.message}")
                legs.append((sol.t, sol.y))
                # which event terminated?
                fired = [
                    (ev_names[k], te[-1]) for k, te in enumerate(sol.t_events) if len(te) > 0
                ]
                for nm, te in fired:
                    if nm == "karman" and "karman" not in events:
                        events["karman"] = float(te)
                if sol.status == 1:  # a terminal event fired
                    term = [
                        (nm, te)
                        for nm, te in fired
                        if nm != "karman"
                    ]
                    # last state at event:
                    y_ev = sol.y[:, -1].copy() if len(sol.t) else y0
                    t_ev = float(sol.t[-1]) if len(sol.t) else t0
                    # solve_ivp appends the event state to y only via sol.y_events
                    nm = term[0][0] if term else "unknown"
                    for k, te in enumerate(sol.t_events):
                        if len(te) > 0 and ev_names[k] == nm:
                            y_ev = sol.y_events[k][-1].copy()
                            t_ev = float(te[-1])
                    # record the exact event state (t_eval sampling stops
                    # short of it; near orbital speed 1 s ~ 75 km of sma)
                    legs.append((np.array([t_ev]), y_ev.reshape(7, 1).copy()))
                    if nm == "fairing":
                        events["fairing_jettison"] = t_ev
                        y_ev[6] -= veh.fairing_mass
                        fairing_attached = False
                        t0, y0 = t_ev, y_ev
                        continue  # resume same phase without fairing
                    reason = nm
                    return legs, reason, t_ev, y_ev
                # ran to t_end
                return legs, "time_end", float(sol.t[-1]), sol.y[:, -1].copy()
            return legs, reason, t0, y0

        def store(name, stage_idx, legs, reason):
            for tt, yy in legs:
                if len(tt):
                    phases.append(PhaseSamples(name, stage_idx, tt, yy, reason))

        # -- Phase 1: vertical rise -------------------------------------
        g1 = lambda t, r, v: gd.thrust_direction_vertical(r, t)
        legs, reason, t_now, y_now = run_phase(
            "stage1_vertical", 0, g1,
            min(gdc.pitchover_time_s, t_max),
            [("depleted", mass_depletion_event(dry_stack_mass(veh, 0, fairing_attached)))],
            y_now, t_now,
        )
        store("stage1_vertical", 0, legs, reason)
        events["pitchover"] = t_now
        if reason == "impact":
            status = "impact"
        else:
            # -- Phase 2: pitch kick + gravity turn to MECO --------------
            t_kick = t_now
            pk = np.deg2rad(gdc.pitch_kick_deg)

            def g2(t, r, v, _tk=t_kick):
                if t < _tk + gdc.kick_duration_s:
                    return gd.thrust_direction_pitch_kick(
                        r, t, _tk, gdc.kick_duration_s, pk, m.azimuth
                    )
                return gd.thrust_direction_gravity_turn(r, v)

            legs, reason, t_now, y_now = run_phase(
                "stage1_ascent", 0, g2, t_max,
                [("depleted", mass_depletion_event(dry_stack_mass(veh, 0, fairing_attached)))],
                y_now, t_now,
            )
            store("stage1_ascent", 0, legs, reason)
            if reason == "impact":
                status = "impact"
            elif reason == "depleted":
                events["meco"] = t_now
                # stage separation: drop stage-1 dry mass
                y_now[6] -= veh.stages[0].dry_mass
                events["stage_separation"] = t_now
                if stop_after_separation:
                    return self._assemble(phases, events, "stage1_only", notes)
                # -- Phase 3: separation coast ---------------------------
                legs, reason, t_now, y_now = run_phase(
                    "separation_coast", -1, None,
                    min(t_now + veh.interstage_coast, t_max), [], y_now, t_now,
                )
                store("separation_coast", -1, legs, reason)
                if reason == "impact":
                    status = "impact"
                elif len(veh.stages) < 2:
                    status = "depleted_before_target"
                else:
                    # -- Phase 4: stage-2 burn ----------------------------
                    events["stage2_ignition"] = t_now
                    s2 = veh.stages[1]
                    t_ign, tb2 = t_now, s2.burn_time
                    p0 = np.deg2rad(gdc.stage2_pitch0_deg)
                    p1 = np.deg2rad(gdc.stage2_pitch1_deg)

                    def g4(t, r, v):
                        frac = (t - t_ign) / tb2
                        return gd.thrust_direction_linear_pitch(
                            r, v, t, frac, p0, p1, m.azimuth
                        )

                    extra = [
                        ("depleted", mass_depletion_event(dry_stack_mass(veh, 1, fairing_attached)))
                    ]
                    if sim.cutoff_mode == "energy_target":
                        extra.append(("energy_target", specific_energy_event(self.energy_target)))
                    legs, reason, t_now, y_now = run_phase(
                        "stage2_burn", 1, g4, t_max, extra, y_now, t_now
                    )
                    store("stage2_burn", 1, legs, reason)
                    if reason == "impact":
                        status = "impact"
                    elif reason == "energy_target":
                        events["seco"] = t_now
                        events["insertion"] = t_now
                        status = "inserted"
                    elif reason == "depleted":
                        events["seco"] = t_now
                        status = (
                            "inserted" if sim.cutoff_mode == "depletion" else "depleted_before_target"
                        )
                        if status == "depleted_before_target":
                            notes.append(
                                "stage 2 propellant depleted before reaching target energy"
                            )
                    else:
                        notes.append(f"stage2_burn ended with reason={reason}")
                    # -- Phase 5: optional coast -------------------------
                    if status == "inserted" and sim.post_insertion_coast_s > 0:
                        legs, reason, t_now, y_now = run_phase(
                            "post_insertion_coast", -1, None,
                            min(t_now + sim.post_insertion_coast_s, t_max), [], y_now, t_now,
                        )
                        store("post_insertion_coast", -1, legs, reason)
            else:
                notes.append(f"stage1_ascent ended with reason={reason}")

        return self._assemble(phases, events, status, notes)

    # ------------------------------------------------------------ assemble
    def _assemble(self, phases, events, status, notes) -> Trajectory:
        ts, ys, names, stages = [], [], [], []
        t_prev = -1.0
        for ph in phases:
            for j in range(ph.t.shape[0]):
                if ph.t[j] <= t_prev + 1e-12:
                    continue
                ts.append(ph.t[j])
                ys.append(ph.y[:, j])
                names.append(ph.name)
                stages.append(ph.stage_index)
                t_prev = ph.t[j]
        t = np.array(ts)
        y = np.array(ys).T if ys else np.zeros((7, 0))
        n = t.shape[0]
        r = y[0:3].T
        v = y[3:6].T
        mass = y[6]
        lat = np.zeros(n)
        lon = np.zeros(n)
        alt = np.zeros(n)
        q = np.zeros(n)
        mch = np.zeros(n)
        gam = np.zeros(n)
        vrel = np.zeros(n)
        a_thr = np.zeros((n, 3))
        a_drg = np.zeros((n, 3))
        a_grv = np.zeros((n, 3))
        veh = self.mission.vehicle
        sim = self.sim
        # guidance re-evaluation for recording thrust vectors
        for i in range(n):
            ri, vi, mi, ti = r[i], v[i], mass[i], t[i]
            r_ecef, _ = eci_to_ecef(ri, None, ti)
            la, lo, al = ecef_to_geodetic(r_ecef)
            lat[i], lon[i], alt[i] = la, lo, al
            st = self.atmo.at(al)
            q[i] = dynamic_pressure(ri, vi, st)
            mch[i] = mach_number(ri, vi, st)
            gam[i] = flight_path_angle(ri, vi)
            vrel[i] = np.linalg.norm(velocity_relative_to_atmosphere(ri, vi))
            a_grv[i] = gravity_total(ri, include_j2=sim.include_j2)
            if sim.include_drag and st.density > 0:
                cd = veh.drag.cd(mch[i])
                a_drg[i] = drag_acceleration(
                    ri, vi, max(mi, 1.0), st, cd, veh.drag.frontal_area,
                    rotating_atmosphere=sim.include_earth_rotation,
                )
            si = stages[i]
            if si >= 0:
                stg = veh.stages[si]
                thrust = stg.engine.thrust_at_pressure(st.pressure) * stg.n_engines * stg.throttle
                # direction: recompute from stored phase logic is costly; use
                # velocity-relative dir as recording approximation for ascent,
                # exact vector not needed for budget (see metrics module note)
                a_thr[i] = np.zeros(3)
                a_thr[i][:] = thrust / max(mi, 1.0) * _record_thrust_dir(
                    names[i], ri, vi, ti, self.mission, events
                )
        traj = Trajectory(
            t=t, r_eci=r, v_eci=v, mass=mass, phase=names, stage=np.array(stages),
            lat=lat, lon=lon, alt=alt,
            v_inertial=np.linalg.norm(v, axis=1) if n else np.zeros(0),
            v_rel=vrel, q_dyn=q, mach=mch, gamma=gam,
            a_thrust=a_thr, a_drag=a_drg, a_gravity=a_grv,
            events=events, status=status, notes=notes,
        )
        if n:
            traj.events["max_q"] = float(t[int(np.argmax(q))])
        return traj


def _record_thrust_dir(phase_name, r, v, t, mission, events):
    """Re-evaluate the guidance direction for the recorded time series."""
    gdc = mission.guidance
    if phase_name == "stage1_vertical":
        return gd.thrust_direction_vertical(r, t)
    if phase_name == "stage1_ascent":
        t_kick = events.get("pitchover", gdc.pitchover_time_s)
        if t < t_kick + gdc.kick_duration_s:
            return gd.thrust_direction_pitch_kick(
                r, t, t_kick, gdc.kick_duration_s, np.deg2rad(gdc.pitch_kick_deg), mission.azimuth
            )
        return gd.thrust_direction_gravity_turn(r, v)
    if phase_name == "stage2_burn":
        t_ign = events.get("stage2_ignition", t)
        tb = mission.vehicle.stages[1].burn_time
        return gd.thrust_direction_linear_pitch(
            r, v, t, (t - t_ign) / tb,
            np.deg2rad(gdc.stage2_pitch0_deg), np.deg2rad(gdc.stage2_pitch1_deg),
            mission.azimuth,
        )
    return np.zeros(3)
