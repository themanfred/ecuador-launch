"""Run provenance capture: everything needed to reproduce a run."""

from __future__ import annotations

import hashlib
import platform
import subprocess
import sys
from datetime import datetime, timezone
from importlib import metadata


_TRACKED_PACKAGES = [
    "numpy", "scipy", "pydantic", "PyYAML", "joblib", "pandas", "pyarrow",
    "matplotlib", "plotly", "shapely", "pyproj", "typer",
]


def git_commit() -> str | None:
    """Current git commit hash, or None outside a repo."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5
        )
        return out.stdout.strip() if out.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):  # pragma: no cover
        return None


def collect_provenance(config_hash: str, seed: int, extra: dict | None = None) -> dict:
    """Assemble the provenance record for one run."""
    versions = {}
    for pkg in _TRACKED_PACKAGES:
        try:
            versions[pkg] = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            versions[pkg] = None
    rec = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "config_hash": config_hash,
        "seed": seed,
        "python": sys.version,
        "platform": platform.platform(),
        "package_versions": versions,
        "git_commit": git_commit(),
        "data_versions": "see data/VERSIONS.md",
    }
    if extra:
        rec.update(extra)
    return rec


def make_run_id(mission_name: str, config_hash: str) -> str:
    """Deterministic-prefix run id: <mission>-<utc stamp>-<hash8>."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{mission_name}-{stamp}-{config_hash[:8]}"


def file_sha256(path) -> str:
    """SHA-256 of a file (for dataset pinning)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()
