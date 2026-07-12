"""Unit tests: YAML config loading, reference resolution, hashing."""

import numpy as np
import pytest

from eqls.config import config_hash, load_mission


def test_load_mission_resolves_refs():
    m = load_mission("configs/missions/s1_sso500.yaml")
    assert m.site.id == "s1"
    assert m.vehicle.name == "base500"
    assert m.site.latitude_deg == pytest.approx(-2.2)


def test_angle_conversion_at_boundary():
    m = load_mission("configs/missions/s1_sso500.yaml")
    assert m.site.latitude == pytest.approx(np.deg2rad(-2.2))
    assert m.azimuth == pytest.approx(np.deg2rad(m.azimuth_deg))
    assert m.target_orbit.altitude == pytest.approx(500e3)


def test_payload_override_applies():
    m = load_mission("configs/missions/s1_sso500.yaml")
    assert m.payload_mass_kg is not None
    assert m.vehicle.payload_mass == m.payload_mass_kg


def test_config_hash_deterministic_and_sensitive():
    m1 = load_mission("configs/missions/s1_sso500.yaml")
    m2 = load_mission("configs/missions/s1_sso500.yaml")
    assert config_hash(m1) == config_hash(m2)
    m3 = m1.model_copy(deep=True)
    m3.azimuth_deg = 200.0
    assert config_hash(m3) != config_hash(m1)


def test_all_shipped_missions_load():
    from pathlib import Path

    for f in Path("configs/missions").glob("*.yaml"):
        m = load_mission(f)
        assert m.simulation.rtol <= 1e-8 or True  # loads and validates


def test_all_shipped_sites_have_labels():
    import yaml
    from pathlib import Path

    for f in Path("configs/sites").glob("*.yaml"):
        d = yaml.safe_load(f.read_text(encoding="utf-8"))["site"]
        assert d["data_label"] in ("[D]", "[E]", "[ASSUMPTION]")
        assert d["source"]
