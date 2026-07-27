"""
CRUD helpers. Kept as plain functions (not a repository class) since
there's only one table so far — add structure later if it grows.
"""
import json
from typing import Optional

from sqlmodel import Session as DBSession
from sqlmodel import func, select

from app.db.models import Session


def create_session(
    db: DBSession,
    *,
    model_used: str,
    predicted_class: str,
    confidence: float,
    gamma_probability: float,
    is_threat: bool,
    is_anomalous: bool,
    features: dict,
    source: str = "simulated",
    true_label: Optional[str] = None,
) -> Session:
    row = Session(
        model_used=model_used,
        predicted_class=predicted_class,
        confidence=confidence,
        gamma_probability=gamma_probability,
        is_threat=is_threat,
        is_anomalous=is_anomalous,
        true_label=true_label,
        features_json=json.dumps(features),
        source=source,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_session_by_id(db: DBSession, session_id: int) -> Optional[Session]:
    return db.get(Session, session_id)


def get_recent_sessions(
    db: DBSession,
    *,
    limit: int = 50,
    offset: int = 0,
    predicted_class: Optional[str] = None,
    is_threat: Optional[bool] = None,
) -> list[Session]:
    query = select(Session).order_by(Session.created_at.desc())
    if predicted_class is not None:
        query = query.where(Session.predicted_class == predicted_class)
    if is_threat is not None:
        query = query.where(Session.is_threat == is_threat)
    query = query.offset(offset).limit(limit)
    return list(db.exec(query))


def get_stats(db: DBSession) -> dict:
    total = db.exec(select(func.count()).select_from(Session)).one()
    threats = db.exec(
        select(func.count()).select_from(Session).where(Session.is_threat == True)  # noqa: E712
    ).one()
    anomalies = db.exec(
        select(func.count()).select_from(Session).where(Session.is_anomalous == True)  # noqa: E712
    ).one()

    by_class_rows = db.exec(
        select(Session.predicted_class, func.count()).group_by(Session.predicted_class)
    ).all()
    by_class = {label: count for label, count in by_class_rows}

    return {
        "total_sessions": total,
        "threat_count": threats,
        "anomalous_count": anomalies,
        "normal_count": total - anomalies,
        "by_class": by_class,
    }