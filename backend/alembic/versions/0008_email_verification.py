# ===== Yeh file kya karti hai =====
# Migration 8: email verification (OTP).
# users.email_verified = user ne email pe aaya 6-digit code daal diya ya nahi.
# Pehle se bane users ko verified maan lete hain (taaki unka login na tute).
# email_verification_codes = har user ka abhi wala code (sirf hash save hota hai, asli code nahi).

"""Email verification with one-time codes.

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-30
"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("email_verified", sa.Boolean, server_default="false", nullable=False),
    )
    # Existing accounts (seed users, admins, earlier sign-ups) keep working.
    op.execute("UPDATE users SET email_verified = true")
    op.create_table(
        "email_verification_codes",
        # One active code per user: a new code replaces the old one.
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("code_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer, server_default="0", nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("email_verification_codes")
    op.drop_column("users", "email_verified")
