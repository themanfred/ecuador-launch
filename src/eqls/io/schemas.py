"""Stable JSON summary schema (PRD Phase O)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RunSummarySchema(BaseModel):
    """Validated structure of summary.json (extra keys allowed)."""

    model_config = {"extra": "allow"}

    run_id: str
    status: str
    site: str
    vehicle: str
    mission: str
    seed: int
    inputs: dict = Field(default_factory=dict)
    events: dict = Field(default_factory=dict)
    orbit: dict = Field(default_factory=dict)
    delta_v_budget: dict = Field(default_factory=dict)
    payload: dict = Field(default_factory=dict)
    corridor: dict = Field(default_factory=dict)
    uncertainty: dict = Field(default_factory=dict)
    validation: dict = Field(default_factory=dict)
    provenance: dict = Field(default_factory=dict)
