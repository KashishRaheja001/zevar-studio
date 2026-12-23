"""An app database made by an older version must keep working after an update."""
from sqlalchemy import create_engine, inspect, text

from app.db import Base
from app.db.session import add_missing_columns


def _old_database(tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'old.db').as_posix()}")
    Base.metadata.create_all(engine)
    with engine.begin() as c:
        c.execute(text("DROP INDEX idx_jobs_created"))
        for column in ("exact_piece", "exact_fallback", "source_mode"):
            c.execute(text(f"ALTER TABLE jobs DROP COLUMN {column}"))
        c.execute(text("INSERT INTO users (id, email, password_hash, created_at) VALUES ('u', 'e', 'h', 'n')"))
    return engine


def test_missing_columns_and_indexes_are_added_and_data_kept(tmp_path):
    engine = _old_database(tmp_path)
    add_missing_columns(engine)
    add_missing_columns(engine)  # safe on every start
    assert {"exact_piece", "exact_fallback", "source_mode"} <= {c["name"] for c in inspect(engine).get_columns("jobs")}
    assert "idx_jobs_created" in {i["name"] for i in inspect(engine).get_indexes("jobs")}
    with engine.connect() as c:
        assert c.execute(text("SELECT count(*) FROM users")).scalar() == 1


def test_databases_managed_by_alembic_are_left_alone(tmp_path):
    engine = _old_database(tmp_path)
    with engine.begin() as c:
        c.execute(text("CREATE TABLE alembic_version (version_num TEXT)"))
    add_missing_columns(engine)
    assert "exact_piece" not in {c["name"] for c in inspect(engine).get_columns("jobs")}
