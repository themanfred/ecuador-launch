"""EQLS — Ecuador Equatorial Launch Simulator.

Open, reproducible 3-DOF + Monte Carlo launch-site trade study
(prefeasibility level). NOT an operational guidance tool: no 6-DOF, no
closed-loop control, no operational impact coordinates (IIP published at
>= 0.1 deg; dispersions only as aggregated ellipses).
"""

__version__ = "0.1.0"

from .config import MissionConfig, load_mission  # noqa: F401
from .dynamics.propagator import AscentPropagator, Trajectory  # noqa: F401
