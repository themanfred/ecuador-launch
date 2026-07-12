"""Publication figure registry: every published figure maps to a
regeneration command (golden rule: no figure without a command)."""

from __future__ import annotations

FIGURES: dict[str, dict] = {
    "fig-1": {
        "title": "World map of the 6 sites with GREEN/AMBER/RED corridors",
        "command": "eqls reproduce fig-1",
        "requires": ["campaign C2/C3 results", "geodata (data/VERSIONS.md)"],
        "status": "pending campaigns",
    },
    "fig-2": {
        "title": "Max payload vs target inclination, one curve per site (H1)",
        "command": "eqls reproduce fig-2",
        "requires": ["campaign C1 results"],
        "status": "pending campaigns",
    },
    "fig-3": {
        "title": "Delta-v decomposition, stacked bars per site/azimuth (RQ1)",
        "command": "eqls reproduce fig-3",
        "requires": ["campaign C1 results"],
        "status": "available (per-run version via eqls visualize <run> --mode dv)",
    },
    "fig-4": {
        "title": "IIP traces + 3-sigma ellipses, S1 SSO corridor (H2)",
        "command": "eqls reproduce fig-4",
        "requires": ["campaign C2 results", "geodata"],
        "status": "pending campaigns",
    },
    "fig-5": {
        "title": "Coast-crossing altitude vs S7 offshore distance (RQ3)",
        "command": "eqls reproduce fig-5",
        "requires": ["campaign C3 results"],
        "status": "pending campaigns",
    },
    "fig-6": {
        "title": "Monthly climate availability heatmap per site (H4)",
        "command": "eqls reproduce fig-6",
        "requires": ["campaign C4 (ERA5 download)"],
        "status": "pending campaigns",
    },
    "fig-7": {
        "title": "Sobol sensitivity indices",
        "command": "eqls reproduce fig-7",
        "requires": ["campaign C5 + SALib"],
        "status": "pending campaigns",
    },
}


def describe(figure_id: str) -> dict:
    """Registry entry for a figure id; raises KeyError with guidance."""
    if figure_id not in FIGURES:
        raise KeyError(
            f"unknown figure id {figure_id!r}; known: {', '.join(sorted(FIGURES))}"
        )
    return FIGURES[figure_id]
