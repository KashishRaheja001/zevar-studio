"""Initial normalized schema for Zevar Studio (SQLAlchemy 2.0).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-20
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("credits", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_admin", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("suspended", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("has_purchased", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.String(length=64), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "ledger",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(length=64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("delta", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=64), nullable=False),
        sa.Column("ref", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.String(length=64), nullable=False),
    )
    op.create_index("idx_ledger_user", "ledger", ["user_id", "id"])
    op.create_index(
        "uq_ledger_idempotent_ref",
        "ledger",
        ["reason", "ref"],
        unique=True,
        sqlite_where=sa.text("reason IN ('refund','purchase') AND ref IS NOT NULL"),
        postgresql_where=sa.text("reason IN ('refund','purchase') AND ref IS NOT NULL"),
    )

    op.create_table(
        "uploads",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("user_id", sa.String(length=64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("path", sa.Text(), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("blur_score", sa.Float(), nullable=True),
        sa.Column("created_at", sa.String(length=64), nullable=False),
    )
    op.create_index("ix_uploads_user_id", "uploads", ["user_id"])

    op.create_table(
        "jobs",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("user_id", sa.String(length=64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("upload_id", sa.String(length=64), sa.ForeignKey("uploads.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("input_url", sa.Text(), nullable=False),
        sa.Column("jewellery_type", sa.String(length=64), nullable=False),
        sa.Column("style", sa.String(length=64), nullable=False),
        sa.Column("output_format", sa.String(length=64), nullable=False),
        sa.Column("quality", sa.String(length=32), nullable=False, server_default="standard"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="queued"),
        sa.Column("credits_used", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("refunded", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("provider", sa.String(length=64), nullable=True),
        sa.Column("output_full_url", sa.Text(), nullable=True),
        sa.Column("output_thumb_url", sa.Text(), nullable=True),
        sa.Column("output_original_url", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("qa_json", sa.Text(), nullable=True),
        sa.Column("duration_s", sa.Float(), nullable=True),
        sa.Column("featured", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.String(length=64), nullable=False),
        sa.Column("started_at", sa.String(length=64), nullable=True),
        sa.Column("completed_at", sa.String(length=64), nullable=True),
    )
    op.create_index("idx_jobs_user", "jobs", ["user_id", "created_at"])
    op.create_index("idx_jobs_status", "jobs", ["status", "created_at"])

    op.create_table(
        "job_uploads",
        sa.Column("job_id", sa.String(length=64), sa.ForeignKey("jobs.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("upload_id", sa.String(length=64), sa.ForeignKey("uploads.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("position", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_index("idx_job_uploads_upload", "job_uploads", ["upload_id"])

    op.create_table(
        "orders",
        sa.Column("id", sa.String(length=128), primary_key=True),
        sa.Column("user_id", sa.String(length=64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("credits", sa.Integer(), nullable=False),
        sa.Column("amount_inr", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="created"),
        sa.Column("payment_id", sa.String(length=128), nullable=True),
        sa.Column("package_key", sa.String(length=64), nullable=True),
        sa.Column("kind", sa.String(length=32), nullable=False, server_default="razorpay"),
        sa.Column("created_at", sa.String(length=64), nullable=False),
        sa.Column("paid_at", sa.String(length=64), nullable=True),
    )
    op.create_index("idx_orders_user_status", "orders", ["user_id", "status"])

    op.create_table(
        "password_resets",
        sa.Column("token_hash", sa.String(length=128), primary_key=True),
        sa.Column("user_id", sa.String(length=64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("expires_at", sa.String(length=64), nullable=False),
        sa.Column("used_at", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.String(length=64), nullable=False),
    )
    op.create_index("idx_resets_user", "password_resets", ["user_id"])

    op.create_table(
        "site_settings",
        sa.Column("key", sa.String(length=64), primary_key=True),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.String(length=64), nullable=False),
    )

    op.create_table(
        "packs",
        sa.Column("key", sa.String(length=64), primary_key=True),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("credits", sa.Integer(), nullable=False),
        sa.Column("price_inr", sa.Integer(), nullable=False),
        sa.Column("list_price_inr", sa.Integer(), nullable=True),
        sa.Column("badge", sa.String(length=64), nullable=True),
        sa.Column("intro", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("active", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("sort", sa.Integer(), nullable=False, server_default="0"),
    )

    op.create_table(
        "prompt_overrides",
        sa.Column("jewellery_type", sa.String(length=64), primary_key=True),
        sa.Column("style", sa.String(length=64), primary_key=True),
        sa.Column("scene_text", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("updated_at", sa.String(length=64), nullable=False),
    )

    op.create_table(
        "prompt_versions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("jewellery_type", sa.String(length=64), nullable=False),
        sa.Column("style", sa.String(length=64), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("scene_text", sa.Text(), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(length=254), nullable=True),
        sa.Column("created_at", sa.String(length=64), nullable=False),
    )

    op.create_table(
        "refund_tickets",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("user_id", sa.String(length=64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_id", sa.String(length=64), sa.ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("resolution", sa.Text(), nullable=True),
        sa.Column("created_at", sa.String(length=64), nullable=False),
        sa.Column("resolved_at", sa.String(length=64), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("refund_tickets")
    op.drop_table("prompt_versions")
    op.drop_table("prompt_overrides")
    op.drop_table("packs")
    op.drop_table("site_settings")
    op.drop_table("password_resets")
    op.drop_table("orders")
    op.drop_table("job_uploads")
    op.drop_table("jobs")
    op.drop_table("uploads")
    op.drop_table("ledger")
    op.drop_table("users")
