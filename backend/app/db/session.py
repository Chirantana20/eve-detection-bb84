"""
Database engine and session management.

SQLite + FastAPI + a separate writer process means two things matter:
  - `check_same_thread=False`, since FastAPI's threadpool and the
    simulator script are different threads/processes touching the file.
  - a short `timeout` isn't enough under concurrent writes, so we rely on
    SQLite's WAL mode (set below) to let one writer and many readers
    coexist without "database is locked" errors.
"""
from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import event
from sqlmodel import Session as DBSession
from sqlmodel import SQLModel, create_engine

from app.core.config import DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, _connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


def create_db_and_tables() -> None:
    """Create tables if they don't exist yet. Safe to call from both
    the API process and the simulator script — whichever starts first
    wins, the other is a no-op."""
    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[DBSession]:
    """FastAPI dependency: yields a DB session per request."""
    with DBSession(engine) as session:
        yield session


@contextmanager
def session_scope() -> Iterator[DBSession]:
    """Context manager for use outside FastAPI (e.g. the simulator script)."""
    with DBSession(engine) as session:
        yield session