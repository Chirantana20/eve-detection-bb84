"""
Session endpoints — read-only. Nothing here writes sessions; that's
the job of simulate_stream.py running as its own process. This API
only ever reads from the DB the script writes into.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session as DBSession

from app.db import crud
from app.db.session import get_session
from app.schemas import SessionDetail, SessionListResponse, SessionSummary

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("", response_model=SessionListResponse)
def list_sessions(
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    predicted_class: Optional[str] = None,
    is_threat: Optional[bool] = None,
    db: DBSession = Depends(get_session),
) -> SessionListResponse:
    """List recent sessions, most recent first. Supports filtering by
    predicted class (e.g. 'gamma') or threat status for the dashboard's
    filter controls."""
    rows = crud.get_recent_sessions(
        db, limit=limit, offset=offset, predicted_class=predicted_class, is_threat=is_threat
    )
    total = crud.get_stats(db)["total_sessions"]
    return SessionListResponse(
        total=total,
        items=[SessionSummary.model_validate(r) for r in rows],
    )


@router.get("/{session_id}", response_model=SessionDetail)
def get_session_detail(session_id: int, db: DBSession = Depends(get_session)) -> SessionDetail:
    """Full record for one session, including its input feature vector —
    useful for a 'why was this flagged' drill-down view."""
    row = crud.get_session_by_id(db, session_id)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return SessionDetail.from_db(row)