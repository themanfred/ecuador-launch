"""CLI smoke tests (typer test runner; no flights)."""

from typer.testing import CliRunner

from eqls.cli import app

runner = CliRunner()


def test_help():
    res = runner.invoke(app, ["--help"])
    assert res.exit_code == 0
    assert "EQLS" in res.output


def test_list_sites():
    res = runner.invoke(app, ["list-sites"])
    assert res.exit_code == 0
    for sid in ("s1", "s7", "kourou", "ksc", "vandenberg", "alcantara"):
        assert sid in res.output


def test_run_dry_run():
    res = runner.invoke(app, ["run", "configs/missions/s1_sso500.yaml", "--dry-run"])
    assert res.exit_code == 0
    assert "config OK" in res.output


def test_run_bad_config_exit_2(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("mission: {name: x}", encoding="utf-8")
    res = runner.invoke(app, ["run", str(bad)])
    assert res.exit_code == 2


def test_reproduce_list():
    res = runner.invoke(app, ["reproduce", "list"])
    assert res.exit_code == 0
    assert "fig-1" in res.output


def test_reproduce_unknown_exit_2():
    res = runner.invoke(app, ["reproduce", "fig-99"])
    assert res.exit_code == 2
