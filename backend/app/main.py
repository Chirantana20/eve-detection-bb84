"""
FastAPI app entry point.

This process only ever READS from the database — session generation and
scoring happens entirely in simulate_stream.py, run separately. Keeping
them as two processes means the API stays responsive (and restartable)
independent of whatever the simulator is doing.

Run with:
    uvicorn app.main:app --reload --port 8000
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import demo, sessions, stats
from app.db.session import create_db_and_tables

app = FastAPI(
    title="QKD Session Monitor",
    description="Read-only API over scored BB84 QKD sessions.",
    version="0.1.0",
)

# Allow the local Vite/React dev server to call this API during development.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(sessions.router)
app.include_router(stats.router)
app.include_router(demo.router)


@app.on_event("startup")
def on_startup() -> None:
    # Safe even if simulate_stream.py already created the tables —
    # create_all is a no-op for tables that already exist.
    create_db_and_tables()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}