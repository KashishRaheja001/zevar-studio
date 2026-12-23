"""Exact-piece option on jobs, and whether the cut-out replaced a failed AI picture.

Revision ID: 0004_exact_piece
Revises: 0003_lookup_indexes
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0004_exact_piece"
down_revision = "0003_lookup_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for name in ("exact_piece", "exact_fallback"):
        op.add_column("jobs", sa.Column(name, sa.Integer(), nullable=False, server_default="0"))


def downgrade() -> None:
    op.drop_column("jobs", "exact_fallback")
    op.drop_column("jobs", "exact_piece")
