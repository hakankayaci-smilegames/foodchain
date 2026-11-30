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


QuestionType = Literal["ingredient_origin", "why_warning", "shared_facility", "risk_impact"]
AnchorStatus = Literal["not_anchored", "pending", "submitted", "confirmed", "failed", "mismatch"]


class RetrievalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lot_id: str = Field(min_length=1)
    question_type: QuestionType
    question: str = Field(min_length=3, max_length=600)
    case_id: str | None = None


class DocumentChunkRecord(BaseModel):
    chunk_id: str
    document_id: str
    version: int
    sha256: str
    ordinal: int
    text: str
    synthetic: bool


class RetrievalResponse(BaseModel):
    lot_id: str
    question_type: QuestionType
    status: Literal["retrieved_only", "insufficient_evidence"]
    graph_snapshot_id: str
    facts: dict
    graph_paths: list[list[str]]
    evidence_ids: list[str]
    chunks: list[DocumentChunkRecord]
    missing: list[str]
    generated_answer: None = None
    demo: bool = True


class AnchorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_id: str = Field(min_length=1, max_length=200)
    version: int = Field(ge=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    schema_version: str = "1.0"
    issuer_key_id: str


class AnchorReceipt(BaseModel):
    provider: str
    status: AnchorStatus
    document_id: str
    version: int
    sha256: str
    chain_id: str | None = None
    transaction_hash: str | None = None
    block_number: int | None = None
    error_code: str | None = None


class AnswerClaim(BaseModel):
    text: str
    support_chunk_ids: list[str]
    support_path_indexes: list[int]


class GeneratedAnswer(BaseModel):
    answer: str
    claims: list[AnswerClaim]
    abstained: bool
