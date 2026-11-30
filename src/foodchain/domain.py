"""Typed canonical contracts for traceability and risk records."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RiskCaseRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    subject_lot_id: str = Field(min_length=1)
    hazard_code: str = Field(min_length=1)
    title: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    status: Literal["investigating", "active", "closed"]
    source_evidence_ids: list[str] = Field(min_length=1)
    synthetic: bool


class RiskImpactPath(BaseModel):
    affected_lot_id: str
    product_name: str
    path_node_ids: list[str]
    path_labels: list[str]
    destination_labels: list[str]
    evidence_ids: list[str]


class RiskImpactResponse(BaseModel):
    case: RiskCaseRecord
    graph_snapshot_id: str
    affected_lot_count: int
    impacts: list[RiskImpactPath]
    demo: bool = True
