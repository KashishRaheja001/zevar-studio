"""Store whether a job needs generative obstruction removal.

Revision ID: 0002_job_source_mode
Revises: 0001_initial_schema
Create Date: 2026-12-20
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_job_source_mode"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "jobs",
        sa.Column("source_mode", sa.String(length=16), nullable=False, server_default="preserve"),
    )


def downgrade() -> None:
    op.drop_column("jobs", "source_mode")
