"""add farmer profile fields

Revision ID: 20261129_03_farmer_profile_fields
Revises: 20261129_02_phase2a_integrity
Create Date: 2026-11-29
"""

from alembic import op
import sqlalchemy as sa


revision = "20261129_03_farmer_profile_fields"
down_revision = "20261129_02_phase2a_integrity"
branch_labels = None
depends_on = None


def _cols(table):
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if not insp.has_table(table):
        return set()
    return {c["name"] for c in insp.get_columns(table)}


def upgrade() -> None:
    cols = _cols("farmers")
    with op.batch_alter_table("farmers") as batch:
        if "tehsil" not in cols:
            batch.add_column(sa.Column("tehsil", sa.String(length=60), nullable=True))
        if "village" not in cols:
            batch.add_column(sa.Column("village", sa.String(length=80), nullable=True))
        if "pin_code" not in cols:
            batch.add_column(sa.Column("pin_code", sa.String(length=10), nullable=True))


def downgrade() -> None:
    # Additive migration; downgrade intentionally omitted to avoid data loss.
    pass
