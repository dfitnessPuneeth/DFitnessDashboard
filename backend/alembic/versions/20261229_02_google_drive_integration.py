"""Add encrypted Google Drive OAuth connection for the gym owner.

Revision ID: 20261229_02
Revises: 20261229_01
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa

revision = "20261229_02"
down_revision = "20261229_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "owner_google_drive_integrations",
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("google_email", sa.Text(), nullable=True),
        sa.Column("refresh_token_encrypted", sa.Text(), nullable=True),
        sa.Column("folder_id", sa.Text(), nullable=True),
        sa.Column("connected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("oauth_state_hash", sa.Text(), nullable=True),
        sa.Column("oauth_state_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["owners.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("owner_id"),
        sa.UniqueConstraint("oauth_state_hash", name="uq_owner_google_drive_oauth_state_hash"),
    )


def downgrade() -> None:
    op.drop_table("owner_google_drive_integrations")
