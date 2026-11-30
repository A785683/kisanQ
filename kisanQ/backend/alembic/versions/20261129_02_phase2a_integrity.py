"""Phase 2A integrity constraints and additive columns.

Revision ID: 20261129_02_phase2a_integrity
Revises: 20261129_01_phase2a_baseline
Create Date: 2026-11-29 15:05:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261129_02_phase2a_integrity"
down_revision: Union[str, Sequence[str], None] = "20261129_01_phase2a_baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(bind, name: str) -> bool:
    insp = sa.inspect(bind)
    return name in insp.get_table_names()


def _has_column(bind, table: str, column: str) -> bool:
    insp = sa.inspect(bind)
    return any(c["name"] == column for c in insp.get_columns(table))


def _has_index(bind, table: str, index_name: str) -> bool:
    insp = sa.inspect(bind)
    return any(i["name"] == index_name for i in insp.get_indexes(table))


def _has_unique(bind, table: str, name: str) -> bool:
    insp = sa.inspect(bind)
    uq = insp.get_unique_constraints(table)
    return any(c.get("name") == name for c in uq)


def upgrade() -> None:
    bind = op.get_bind()

    # Farmers additive columns
    if _has_table(bind, "farmers"):
        with op.batch_alter_table("farmers") as batch:
            if not _has_column(bind, "farmers", "last_login_at"):
                batch.add_column(sa.Column("last_login_at", sa.DateTime(), nullable=True))
            if not _has_column(bind, "farmers", "profile_completed_at"):
                batch.add_column(sa.Column("profile_completed_at", sa.DateTime(), nullable=True))
        # Precheck duplicates before unique constraint
        dupes = bind.execute(sa.text("SELECT phone_hash, COUNT(*) c FROM farmers GROUP BY phone_hash HAVING c > 1")).fetchall()
        if dupes:
            raise RuntimeError(f"Cannot add uq_farmers_phone_hash; duplicate phone_hash rows found: {dupes[:5]}")
        if not _has_unique(bind, "farmers", "uq_farmers_phone_hash"):
            with op.batch_alter_table("farmers") as batch:
                batch.create_unique_constraint("uq_farmers_phone_hash", ["phone_hash"])

    # Slots uniqueness
    if _has_table(bind, "slots"):
        dupes = bind.execute(sa.text(
            "SELECT centre_id, date, start_time, COUNT(*) c FROM slots GROUP BY centre_id, date, start_time HAVING c > 1"
        )).fetchall()
        if dupes:
            raise RuntimeError(f"Cannot add uq_slots_centre_date_start; duplicate slot rows found: {dupes[:5]}")
        if not _has_unique(bind, "slots", "uq_slots_centre_date_start"):
            with op.batch_alter_table("slots") as batch:
                batch.create_unique_constraint("uq_slots_centre_date_start", ["centre_id", "date", "start_time"])

    # Bookings additive columns/indexes
    if _has_table(bind, "bookings"):
        with op.batch_alter_table("bookings") as batch:
            if not _has_column(bind, "bookings", "auth_mode"):
                batch.add_column(sa.Column("auth_mode", sa.String(length=30), nullable=True, server_default="legacy"))
            if not _has_column(bind, "bookings", "cancellation_reason"):
                batch.add_column(sa.Column("cancellation_reason", sa.Text(), nullable=True))
            if not _has_column(bind, "bookings", "cancelled_at"):
                batch.add_column(sa.Column("cancelled_at", sa.DateTime(), nullable=True))
        if not _has_index(bind, "bookings", "idx_bookings_farmer_created"):
            op.create_index("idx_bookings_farmer_created", "bookings", ["farmer_id", "created_at"])
        if not _has_index(bind, "bookings", "idx_bookings_centre_status"):
            op.create_index("idx_bookings_centre_status", "bookings", ["centre_id", "status"])
        if not _has_index(bind, "bookings", "idx_bookings_slot_status"):
            op.create_index("idx_bookings_slot_status", "bookings", ["slot_id", "status"])

    # Messages additive column
    if _has_table(bind, "messages") and not _has_column(bind, "messages", "phone_masked"):
        with op.batch_alter_table("messages") as batch:
            batch.add_column(sa.Column("phone_masked", sa.String(length=20), nullable=True))

    # Audit log indexes
    if _has_table(bind, "audit_log"):
        if not _has_index(bind, "audit_log", "idx_audit_entity"):
            op.create_index("idx_audit_entity", "audit_log", ["entity_type", "entity_id"])
        if not _has_index(bind, "audit_log", "idx_audit_timestamp"):
            op.create_index("idx_audit_timestamp", "audit_log", ["timestamp"])

    # New tables
    if not _has_table(bind, "otp_challenges"):
        op.create_table(
            "otp_challenges",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("phone_hash", sa.String(length=64), nullable=False, index=True),
            sa.Column("phone_masked", sa.String(length=20), nullable=False),
            sa.Column("otp_hash", sa.String(length=128), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="5"),
            sa.Column("consumed_at", sa.DateTime(), nullable=True),
            sa.Column("last_sent_at", sa.DateTime(), nullable=False),
            sa.Column("request_ip", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
        )
        op.create_index("idx_otp_phone_created", "otp_challenges", ["phone_hash", "created_at"])

    if not _has_table(bind, "idempotency_keys"):
        op.create_table(
            "idempotency_keys",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("scope", sa.String(length=80), nullable=False),
            sa.Column("key", sa.String(length=120), nullable=False),
            sa.Column("request_hash", sa.String(length=128), nullable=False),
            sa.Column("response_status", sa.Integer(), nullable=False),
            sa.Column("response_body", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("scope", "key", name="uq_idempotency_scope_key"),
        )
        op.create_index("idx_idempotency_expires", "idempotency_keys", ["expires_at"])


def downgrade() -> None:
    bind = op.get_bind()
    if _has_table(bind, "idempotency_keys"):
        op.drop_index("idx_idempotency_expires", table_name="idempotency_keys")
        op.drop_table("idempotency_keys")
    if _has_table(bind, "otp_challenges"):
        op.drop_index("idx_otp_phone_created", table_name="otp_challenges")
        op.drop_table("otp_challenges")
    # Non-destructive downgrade for additive columns/indexes omitted intentionally for SQLite safety.
