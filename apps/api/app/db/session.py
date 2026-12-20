"""SQLAlchemy 2.0 engine, session management, and SQLite/Postgres initialization."""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from ..config import settings
from .models import Base


def resolve_database_url() -> str:
    """Return normalized SQLAlchemy URL: Postgres from DATABASE_URL or local SQLite fallback."""
    url = (settings.database_url or "").strip()
    if url:
        if url.startswith("postgres://"):
            return "postgresql+psycopg2://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg2://" + url[len("postgresql://"):]
        return url
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{settings.db_path.as_posix()}"


def _make_engine(url: str) -> Engine:
    is_sqlite = url.startswith("sqlite")
    kwargs: dict[str, Any] = {"future": True}
    if is_sqlite:
        kwargs["connect_args"] = {"check_same_thread": False, "timeout": 30}
    else:
        kwargs["pool_pre_ping"] = True
        kwargs["pool_size"] = 5
        kwargs["max_overflow"] = 10

    eng = create_engine(url, **kwargs)
    if is_sqlite:
        @event.listens_for(eng, "connect")
        def _set_sqlite_pragmas(dbapi_conn, _record):
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA journal_mode=WAL")
            cur.execute("PRAGMA foreign_keys=ON")
            cur.execute("PRAGMA busy_timeout=30000")
            cur.close()
    return eng


engine: Engine = _make_engine(resolve_database_url())
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


def is_sqlite() -> bool:
    return engine.dialect.name == "sqlite"


@contextmanager
def session_scope() -> Iterator[Session]:
    """Provide a transactional scope around a series of operations."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except BaseException:
        session.rollback()
        raise
    finally:
        session.close()


def model_to_dict(obj: Any | None) -> dict[str, Any] | None:
    if obj is None:
        return None
    return {col.name: getattr(obj, col.name) for col in obj.__table__.columns}


def init_db() -> None:
    """Create schema on SQLite dev/tests and seed default packs. Prod Postgres uses `alembic upgrade head`."""
    if is_sqlite():
        Base.metadata.create_all(bind=engine)
    from .. import site

    site.seed_packs()
