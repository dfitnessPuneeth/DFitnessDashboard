"""Add metadata columns for member profile photos.

Revision ID: 20261229_01
Revises: 3b5ead0f1ca0
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa

revision = "20261229_01"
down_revision = "3b5ead0f1ca0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("members", sa.Column("photo_content_type", sa.Text(), nullable=True))
    op.add_column("members", sa.Column("photo_size_bytes", sa.Integer(), nullable=True))
    op.add_column("members", sa.Column("photo_updated_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("members", "photo_updated_at")
    op.drop_column("members", "photo_size_bytes")
    op.drop_column("members", "photo_content_type")
