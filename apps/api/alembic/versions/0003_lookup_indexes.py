"""Indexes for the upload-delete check and the admin lists of recent photos and orders.

Revision ID: 0003_lookup_indexes
Revises: 0002_job_source_mode
"""
from __future__ import annotations

from alembic import op

revision = "0003_lookup_indexes"
down_revision = "0002_job_source_mode"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("idx_jobs_upload", "jobs", ["upload_id"])
    op.create_index("idx_jobs_created", "jobs", ["created_at"])
    op.create_index("idx_orders_created", "orders", ["created_at"])


def downgrade() -> None:
    op.drop_index("idx_orders_created", table_name="orders")
    op.drop_index("idx_jobs_created", table_name="jobs")
    op.drop_index("idx_jobs_upload", table_name="jobs")
