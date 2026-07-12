"""EQLS command-line interface (typer).

Commands: run, validate, compare, corridors, monte-carlo, climate,
visualize, reproduce, inspect, list-sites, list-vehicles, list-missions.
Exit codes: 0 success, 1 physics/infeasible, 2 configuration error.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import typer

app = typer.Typer(
    name="eqls",
    help="EQLS — Ecuador Equatorial Launch Simulator (3-DOF prefeasibility).",
    no_args_is_help=True,
    pretty_exceptions_show_locals=False,
)

_CONFIGS = Path("configs")


def _echo(msg: str, quiet: bool) -> None:
    if not quiet:
        typer.echo(msg)


@app.command()
def run(
    config: Path = typer.Argument(..., help="Mission YAML"),
    campaign: str = typer.Option("adhoc", help="Campaign directory name"),
    output_dir: Path = typer.Option(Path("experiments"), "--output-dir"),
    seed: int | None = typer.Option(None, "--seed"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Validate config, do not fly"),
    quiet: bool = typer.Option(False, "--quiet"),
) -> None:
    """Run one mission from YAML and freeze the results."""
    from .config import load_mission
    from .mission.scenarios import run_mission

    try:
        mission = load_mission(config)
    except Exception as exc:  # noqa: BLE001
        typer.echo(f"CONFIG ERROR: {exc}", err=True)
        raise typer.Exit(2)
    if dry_run:
        _echo(f"config OK: {mission.name} (site {mission.site.id}, vehicle "
              f"{mission.vehicle.name}, azimuth {mission.azimuth_deg} deg)", quiet)
        raise typer.Exit(0)
    if seed is not None:
        mission = mission.model_copy(update={"seed": seed})
    traj, summary, run_dir = run_mission(mission, campaign=campaign, experiments_dir=output_dir)
    _echo(f"status: {traj.status}", quiet)
    _echo(f"outcome: {summary['orbit'].get('outcome')}", quiet)
    for r in summary["orbit"].get("reasons", []):
        _echo(f"  - {r}", quiet)
    _echo(f"run dir: {run_dir}", quiet)
    raise typer.Exit(0 if traj.status == "inserted" else 1)


@app.command()
def validate(
    gates: str = typer.Option("c0.1", help="Comma list: c0.1,c0.2,c0.3 or 'all'"),
    quiet: bool = typer.Option(False, "--quiet"),
) -> None:
    """Run C0 validation gates. Campaigns must not run until these pass."""
    from .validation.analytic_orbit import run_gate

    wanted = {g.strip() for g in gates.split(",")} if gates != "all" else {"c0.1", "c0.2", "c0.3"}
    all_pass = True
    reports = []
    if "c0.1" in wanted:
        rep = run_gate()
        reports.append(rep)
        all_pass &= rep["passed"]
        _echo(f"C0.1 analytic orbit: {'PASS' if rep['passed'] else 'FAIL'} "
              f"(v rel err {rep['velocity_rel_error']:.2e}, energy drift "
              f"{rep['energy_drift_rel']:.2e})", quiet)
    if "c0.2" in wanted:
        from .validation.flights import run_gate_c02

        rep = run_gate_c02()
        reports.append(rep)
        all_pass &= rep["passed"]
        _echo(f"C0.2 Electron SSO: {'PASS' if rep['passed'] else 'FAIL'} "
              f"(t_SECO err {rep.get('t_seco_rel_error', float('nan')):.1%}, "
              f"v err {rep.get('v_insertion_rel_error', float('nan')):.1%})", quiet)
    if "c0.3" in wanted:
        from .validation.flights import run_gate_c03

        rep = run_gate_c03()
        reports.append(rep)
        all_pass &= rep["passed"]
        _echo(f"C0.3 Falcon 9 LEO: {'PASS' if rep['passed'] else 'FAIL'} "
              f"(t_SECO err {rep.get('t_seco_rel_error', float('nan')):.1%}, "
              f"v err {rep.get('v_insertion_rel_error', float('nan')):.1%})", quiet)
    out = Path("experiments/validation")
    out.mkdir(parents=True, exist_ok=True)
    (out / "gates_report.json").write_text(json.dumps(reports, indent=1), encoding="utf-8")
    _echo(f"report: {out / 'gates_report.json'}", quiet)
    raise typer.Exit(0 if all_pass else 1)


@app.command()
def compare(
    sites: list[str] = typer.Option(..., "--sites", help="Site ids (repeat or comma-sep)"),
    orbit: str = typer.Option("eq500", help="Orbit preset: eq500|sso500|polar500"),
    vehicle: str = typer.Option("base500"),
    azimuth: float | None = typer.Option(None, help="Override azimuth [deg]"),
    output_dir: Path = typer.Option(Path("experiments"), "--output-dir"),
    quiet: bool = typer.Option(False, "--quiet"),
) -> None:
    """Compare sites for one orbit/vehicle (payload + delta-v table)."""
    from .compare import compare_sites

    site_ids: list[str] = []
    for s in sites:
        site_ids.extend(x.strip() for x in s.split(",") if x.strip())
    table = compare_sites(site_ids, orbit, vehicle, azimuth_deg=azimuth,
                          experiments_dir=output_dir)
    if not quiet:
        cols = ["site", "azimuth_deg", "status", "max_payload_kg", "rotation_pad_ms",
                "gravity_loss_ms", "aero_loss_ms", "steering_loss_ms"]
        typer.echo(" | ".join(f"{c:>16}" for c in cols))
        for row in table:
            typer.echo(" | ".join(f"{str(row.get(c, ''))[:16]:>16}" for c in cols))
    raise typer.Exit(0)


@app.command()
def corridors(
    site: str = typer.Option(..., "--site"),
    sweep: str = typer.Option("150:230:5", "--sweep", help="start:end:step [deg]"),
    vehicle: str = typer.Option("base500"),
    orbit: str = typer.Option("polar500"),
    coast_geojson: Path | None = typer.Option(None, help="Coastline GeoJSON (data/VERSIONS.md)"),
    population_geojson: Path | None = typer.Option(None),
    mc: int = typer.Option(0, "--mc", help="MC samples per azimuth (0 = nominal only)"),
    n_jobs: int = typer.Option(-1, "--n-jobs"),
    output_dir: Path = typer.Option(Path("experiments"), "--output-dir"),
    quiet: bool = typer.Option(False, "--quiet"),
) -> None:
    """Sweep azimuths and classify GREEN/AMBER/RED."""
    from .corridors.sweep import run_sweep

    a0, a1, da = (float(x) for x in sweep.split(":"))
    result = run_sweep(
        site_id=site, vehicle_id=vehicle, orbit=orbit,
        azimuths=np.arange(a0, a1 + 1e-9, da),
        coast_geojson=coast_geojson, population_geojson=population_geojson,
        n_mc=mc, n_jobs=n_jobs, experiments_dir=output_dir,
    )
    if not quiet:
        for v in result["verdicts"]:
            typer.echo(f"az {v['azimuth_deg']:7.2f}: {v['verdict']:6s} "
                       f"coast {v['min_coast_distance_km']:8.1f} km  "
                       + "; ".join(v["causes"] or []))
        typer.echo(f"saved: {result['out_dir']}")
    raise typer.Exit(0)


@app.command("monte-carlo")
def monte_carlo(
    config: Path = typer.Argument(..., help="Mission YAML"),
    n: int = typer.Option(200, "--n", help="Number of LHS samples"),
    seed: int | None = typer.Option(None, "--seed"),
    n_jobs: int = typer.Option(-1, "--n-jobs"),
    output_dir: Path = typer.Option(Path("experiments"), "--output-dir"),
    quiet: bool = typer.Option(False, "--quiet"),
) -> None:
    """LHS Monte Carlo dispersion campaign for one mission."""
    from .config import config_hash, load_mission
    from .io.provenance import collect_provenance, make_run_id
    from .stats.ellipses import fit_ellipses
    from .stats.monte_carlo import run_campaign

    mission = load_mission(config)
    recs = run_campaign(mission, n, seed=seed, n_jobs=n_jobs)
    ok = [r for r in recs if r.get("status") not in (None, "error")]
    errs = [r for r in recs if r.get("status") == "error"]
    lat = np.array([r.get("stage1_drop_lat_deg", np.nan) for r in recs])
    lon = np.array([r.get("stage1_drop_lon_deg", np.nan) for r in recs])
    out: dict = {
        "mission": mission.name, "n_samples": n,
        "seed": seed if seed is not None else mission.seed,
        "n_failed_samples": len(errs),
        "status_counts": {
            s: sum(1 for r in recs if r.get("status") == s)
            for s in {r.get("status") for r in recs}
        },
    }
    try:
        ells = fit_ellipses(lat, lon)
        out["stage1_drop_ellipses"] = [e.published() for e in ells]
    except ValueError as exc:
        out["stage1_drop_ellipses"] = f"not available: {exc}"
    rid = make_run_id(mission.name + "-mc", config_hash(mission))
    run_dir = Path(output_dir) / "monte_carlo" / rid
    run_dir.mkdir(parents=True)
    out["provenance"] = collect_provenance(config_hash(mission), out["seed"])
    (run_dir / "mc_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    # raw per-sample records stay internal to the experiment dir (not for publication)
    (run_dir / "samples_internal.jsonl").write_text(
        "\n".join(json.dumps(r) for r in recs), encoding="utf-8"
    )
    _echo(json.dumps({k: v for k, v in out.items() if k != "provenance"}, indent=1), quiet)
    _echo(f"run dir: {run_dir}", quiet)
    raise typer.Exit(0 if not errs else 1)


@app.command()
def climate(
    config: Path = typer.Argument(..., help="Climate campaign YAML"),
    quiet: bool = typer.Option(False, "--quiet"),
) -> None:
    """Compute launch-window availability from cached ERA5 data."""
    import yaml

    from .climate.era5 import open_dataset
    from .climate.windows import CommitCriteria, availability

    cfg = yaml.safe_load(config.read_text(encoding="utf-8"))
    ds_path = cfg.get("era5_file")
    if not ds_path or not Path(ds_path).exists():
        typer.echo(
            "CONFIG ERROR: 'era5_file' missing or not found. Download via "
            "eqls.climate.era5.fetch_era5 (requires ~/.cdsapirc).", err=True,
        )
        raise typer.Exit(2)
    ds = open_dataset(ds_path)
    crit = CommitCriteria(**cfg.get("criteria", {}))
    wind = np.hypot(ds["u10"].values.ravel(), ds["v10"].values.ravel())
    precip = ds["tp"].values.ravel() * 1000.0  # m -> mm
    rep = availability(wind, precip, criteria=crit)
    _echo(json.dumps(rep, indent=1), quiet)
    raise typer.Exit(0)


@app.command()
def visualize(
    run_id: str = typer.Argument(..., help="Run id or path to run directory"),
    mode: str = typer.Option("3d", "--mode", help="3d | profile | dv | 3d-html"),
    output_dir: Path = typer.Option(Path("experiments"), "--output-dir"),
    quiet: bool = typer.Option(False, "--quiet"),
) -> None:
    """Regenerate figures for a frozen run."""
    from .visualization.viz_run import visualize_run

    try:
        out = visualize_run(run_id, mode=mode, experiments_dir=output_dir)
    except FileNotFoundError as exc:
        typer.echo(f"ERROR: {exc}", err=True)
        raise typer.Exit(2)
    _echo(f"figure: {out}", quiet)
    raise typer.Exit(0)


@app.command()
def reproduce(
    figure_id: str = typer.Argument(..., help="e.g. fig-1 .. fig-7 or 'list'"),
) -> None:
    """Describe/regenerate a published figure (registry-driven)."""
    from .visualization.publication import FIGURES, describe

    if figure_id == "list":
        for k, v in FIGURES.items():
            typer.echo(f"{k}: {v['title']}  [{v['status']}]")
        raise typer.Exit(0)
    try:
        entry = describe(figure_id)
    except KeyError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2)
    typer.echo(json.dumps(entry, indent=1))
    if "pending campaigns" in entry["status"]:
        typer.echo("This figure requires campaign results that are not yet generated. "
                   "Run the corresponding campaign first (C0 gates must pass).", err=True)
        raise typer.Exit(1)
    raise typer.Exit(0)


@app.command()
def inspect(
    run_id: str = typer.Argument(...),
    output_dir: Path = typer.Option(Path("experiments"), "--output-dir"),
) -> None:
    """Print the frozen summary of a run."""
    hits = list(Path(output_dir).glob(f"*/{run_id}")) + (
        [Path(run_id)] if Path(run_id).is_dir() else []
    )
    if not hits:
        hits = list(Path(output_dir).glob(f"*/*{run_id}*"))
    if not hits:
        typer.echo(f"run not found: {run_id}", err=True)
        raise typer.Exit(2)
    typer.echo((hits[0] / "summary.json").read_text(encoding="utf-8"))


def _list_configs(kind: str) -> None:
    d = _CONFIGS / kind
    if not d.is_dir():
        typer.echo(f"no {kind} directory at {d}", err=True)
        raise typer.Exit(2)
    for f in sorted(d.glob("*.yaml")):
        typer.echo(f.stem)


@app.command("list-sites")
def list_sites() -> None:
    """List available site configs."""
    _list_configs("sites")


@app.command("list-vehicles")
def list_vehicles() -> None:
    """List available vehicle configs."""
    _list_configs("vehicles")


@app.command("list-missions")
def list_missions() -> None:
    """List available mission configs."""
    _list_configs("missions")


def main() -> None:  # entry point
    app()


if __name__ == "__main__":
    sys.exit(main())
