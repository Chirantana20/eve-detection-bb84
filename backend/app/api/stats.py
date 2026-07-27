"""Stats endpoint — powers the dashboard's summary cards (total, threats,
anomalies, normal, breakdown by predicted class)."""
from fastapi import APIRouter, Depends
from sqlmodel import Session as DBSession

from app.db import crud
from app.db.session import get_session
from app.schemas import StatsResponse

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("", response_model=StatsResponse)
def get_stats(db: DBSession = Depends(get_session)) -> StatsResponse:
    return StatsResponse(**crud.get_stats(db))