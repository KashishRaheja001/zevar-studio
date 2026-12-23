"""SQLAlchemy 2.0 engine, session management, and SQLite/Postgres initialization."""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

from sqlalchemy import Engine, create_engine, event, inspect, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.schema import CreateColumn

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


def add_missing_columns(eng: Engine) -> None:
    """Bring a SQLite file made by an older version up to date: create_all only adds whole tables.

    Files managed by Alembic are left to `alembic upgrade head`.
    """
    found = inspect(eng)
    tables = set(found.get_table_names())
    if "alembic_version" in tables:
        return
    for table in Base.metadata.sorted_tables:
        if table.name not in tables:
            continue
        have = {c["name"] for c in found.get_columns(table.name)}
        with eng.begin() as conn:
            for column in table.columns:
                if column.name not in have:
                    spec = str(CreateColumn(column).compile(dialect=eng.dialect)).strip()
                    conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN {spec}'))
        for index in table.indexes:
            index.create(eng, checkfirst=True)


def init_db() -> None:
    """Create schema on SQLite dev/tests and seed default packs. Prod Postgres uses `alembic upgrade head`."""
    if is_sqlite():
        Base.metadata.create_all(bind=engine)
        add_missing_columns(engine)
    from .. import site

    site.seed_packs()
