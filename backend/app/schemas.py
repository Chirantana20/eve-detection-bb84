"""
API request/response schemas.

Kept separate from app.db.models.Session on purpose: the DB model is
about storage (e.g. features stored as a JSON string), the API schema
is about what a client should see (e.g. features as a real dict, and
never accidentally exposing an internal-only field).
"""
import json
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class SessionSummary(BaseModel):
    """One row in the session list / dashboard table."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    model_used: str
    source: str
    predicted_class: str
    confidence: float
    gamma_probability: float
    is_threat: bool
    is_anomalous: bool
    true_label: Optional[str] = None


class SessionDetail(SessionSummary):
    """Full record for a single session, including its input features."""

    features: dict[str, float]

    @classmethod
    def from_db(cls, db_session) -> "SessionDetail":
        data = SessionSummary.model_validate(db_session).model_dump()
        data["features"] = json.loads(db_session.features_json)
        return cls(**data)


class SessionListResponse(BaseModel):
    total: int
    items: list[SessionSummary]


class StatsResponse(BaseModel):
    total_sessions: int
    threat_count: int
    anomalous_count: int
    normal_count: int
    by_class: dict[str, int]


class SimulateStatusResponse(BaseModel):
    running: bool
    interval_seconds: int
    message: str


class BB84DemoRequest(BaseModel):
    n_bits: int = 20
    eve_present: bool = False
    seed: Optional[int] = None


class QubitTraceSchema(BaseModel):
    index: int
    alice_bit: int
    alice_basis: str
    eve_basis: Optional[str] = None
    eve_bit: Optional[int] = None
    bob_basis: str
    bob_bit: int
    sifted: bool
    mismatch: Optional[bool] = None


class BB84DemoResponse(BaseModel):
    n_bits: int
    eve_present: bool
    qubits: list[QubitTraceSchema]
    alice_key: str
    bob_key: str
    sifted_length: int
    qber: float
    eve_detected: bool
    detection_threshold: float