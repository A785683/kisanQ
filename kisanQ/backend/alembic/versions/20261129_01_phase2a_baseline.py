"""Phase 2A baseline marker for existing KisanQ schema.

Revision ID: 20261129_01_phase2a_baseline
Revises: 
Create Date: 2026-11-29 15:00:00

This baseline is intentionally non-destructive. For existing populated databases,
stamp this revision after verifying schema compatibility.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20261129_01_phase2a_baseline"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Baseline marker. Existing deployments should use `alembic stamp` after backup/inspection.
    pass


def downgrade() -> None:
    pass
