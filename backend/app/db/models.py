"""
Database table definitions.

One table for now: `Session`, one row per scored QKD session. The
`features_json` column keeps the original 83 feature values around so
a flagged session can be inspected later without re-generating it.
"""
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Session(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    # When this session was scored and written to the DB.
    created_at: datetime = Field(default_factory=_utcnow, index=True)

    # Which trained model produced this verdict (xgboost, random_forest, ...).
    model_used: str

    # Where the session came from: "simulated" (from the standalone script)
    # or "batch" (uploaded/scored in bulk).
    source: str = Field(default="simulated", index=True)

    # Model output.
    predicted_class: str = Field(index=True)
    confidence: float
    gamma_probability: float
    is_threat: bool = Field(index=True)
    is_anomalous: bool = Field(index=True)

    # The ground-truth label, if known (only set when replaying labeled
    # holdout data in simulation — real sessions wouldn't have this).
    true_label: Optional[str] = Field(default=None)

    # The 83 input features, serialized as a JSON string, so a flagged
    # session can be inspected or re-scored later without regenerating it.
    features_json: str