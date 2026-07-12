"""Instantaneous impact point (IIP) computation.

For each ascent state, the IIP is where the vehicle would land if thrust
stopped instantly: a ballistic propagation (gravity + drag, no thrust) to
geodetic altitude 0, projected to WGS-84 latitude/longitude.

DUAL-USE POLICY (enforced here, not just documented):
- :func:`published_trace` quantizes coordinates to >= 0.1 deg and returns
  an aggregated polyline — suitable for publication.
- Raw (unquantized) traces exist only in memory for internal geometry
  work (distance-to-coast); they are never written by the io layer.
This is a prefeasibility indicator, NOT an operational impact prediction.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp

from ..constants import KARMAN_ALTITUDE
from ..coordinates import ecef_to_geodetic, eci_to_ecef
from ..dynamics.atmosphere import USStandardAtmosphere1976
from ..dynamics.events import altitude_crossing_event
from ..dynamics.forces import drag_acceleration, geodetic_altitude, mach_number
from ..dynamics.gravity import gravity_total
from ..dynamics.propagator import Trajectory
from ..vehicle.models import DragModel

_MIN_PUBLISH_RES_DEG = 0.1  # hard floor, do not lower (RNF3)


@dataclass
class IIPTrace:
    """IIP ground trace. Internal resolution; publish via published_trace()."""

    t: np.ndarray  # ascent time of each source state [s]
    lat_deg: np.ndarray
    lon_deg: np.ndarray
    source_altitude_m: np.ndarray
    valid: np.ndarray  # False where ballistic propagation failed/orbital


def _ballistic_impact(
    r0: np.ndarray, v0: np.ndarray, m: float, t0: float,
    drag: DragModel, atmo: USStandardAtmosphere1976,
    rtol: float = 1e-6, max_time: float = 4000.0,
) -> tuple[float, float] | None:
    """Propagate ballistically to the ground; returns (lat, lon) [rad] or None."""

    def rhs(t, y):
        r, v = y[0:3], y[3:6]
        a = gravity_total(r, include_j2=True)
        alt = geodetic_altitude(r, t)
        st = atmo.at(alt)
        if st.density > 0.0:
            cd = drag.cd(mach_number(r, v, st))
            a = a + drag_acceleration(r, v, m, st, cd, drag.frontal_area)
        return np.concatenate([v, a])

    ev = altitude_crossing_event(0.0, direction=-1, terminal=True)
    sol = solve_ivp(
        rhs, (t0, t0 + max_time), np.concatenate([r0, v0]),
        method="DOP853", rtol=rtol, atol=rtol, events=[ev],
    )
    if not sol.success or len(sol.t_events[0]) == 0:
        return None  # did not come down within max_time (near-orbital)
    y_imp = sol.y_events[0][-1]
    t_imp = float(sol.t_events[0][-1])
    r_ecef, _ = eci_to_ecef(y_imp[0:3], None, t_imp)
    lat, lon, _ = ecef_to_geodetic(r_ecef)
    return lat, lon


def compute_iip_trace(
    traj: Trajectory,
    drag: DragModel,
    stride: int = 5,
    max_source_altitude: float = 2.0 * KARMAN_ALTITUDE,
    upper_policy: str = "vallado_exponential",
) -> IIPTrace:
    """IIP trace along an ascent trajectory (internal resolution).

    Parameters
    ----------
    traj : Trajectory
    drag : DragModel
        Ballistic body model for the falling vehicle [ASSUMPTION: intact
        stack aerodynamics; adequate for corridor prefeasibility].
    stride : int
        Take every ``stride``-th ascent sample.
    max_source_altitude : float
        Stop tracing above this altitude [m] (IIP becomes near-orbital and
        meaningless for range safety; overflight assessed separately).
    """
    atmo = USStandardAtmosphere1976(upper_policy)
    idx = range(0, len(traj.t), max(stride, 1))
    ts, lats, lons, alts, valid = [], [], [], [], []
    for i in idx:
        if traj.alt[i] > max_source_altitude:
            continue
        res = _ballistic_impact(
            traj.r_eci[i], traj.v_eci[i], max(float(traj.mass[i]), 1.0),
            float(traj.t[i]), drag, atmo,
        )
        ts.append(traj.t[i])
        alts.append(traj.alt[i])
        if res is None:
            lats.append(np.nan)
            lons.append(np.nan)
            valid.append(False)
        else:
            lats.append(np.rad2deg(res[0]))
            lons.append(np.rad2deg(res[1]))
            valid.append(True)
    return IIPTrace(
        t=np.array(ts), lat_deg=np.array(lats), lon_deg=np.array(lons),
        source_altitude_m=np.array(alts), valid=np.array(valid, dtype=bool),
    )


def published_trace(trace: IIPTrace, resolution_deg: float = 0.1) -> dict:
    """Aggregated, quantized IIP trace for publication (>= 0.1 deg).

    Raises
    ------
    ValueError
        If a resolution finer than the 0.1 deg dual-use floor is requested.
    """
    if resolution_deg < _MIN_PUBLISH_RES_DEG:
        raise ValueError(
            f"published IIP resolution must be >= {_MIN_PUBLISH_RES_DEG} deg (dual-use policy)"
        )
    q = resolution_deg
    ok = trace.valid
    lat_q = np.round(trace.lat_deg[ok] / q) * q
    lon_q = np.round(trace.lon_deg[ok] / q) * q
    # collapse consecutive duplicates
    pts, last = [], None
    for la, lo in zip(lat_q, lon_q):
        if last is None or (la, lo) != last:
            pts.append([float(lo), float(la)])
            last = (la, lo)
    return {
        "type": "Feature",
        "geometry": {"type": "LineString", "coordinates": pts},
        "properties": {
            "resolution_deg": q,
            "n_source_states": int(ok.sum()),
            "note": "3-DOF prefeasibility IIP trace, aggregated and quantized; "
            "not an operational impact prediction",
        },
    }
