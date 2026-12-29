"""Persist the encrypted PKCE verifier for Google Drive OAuth.

Revision ID: 20261229_03
Revises: 20261229_02
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa

revision = "20261229_03"
down_revision = "20261229_02"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "owner_google_drive_integrations",
        sa.Column("oauth_code_verifier_encrypted", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("owner_google_drive_integrations", "oauth_code_verifier_encrypted")
