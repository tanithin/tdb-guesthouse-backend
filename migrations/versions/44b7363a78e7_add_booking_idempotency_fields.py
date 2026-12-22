"""add booking idempotency fields

Revision ID: 44b7363a78e7
Revises: c7674810fbf3
Create Date: 2026-12-22 11:00:45.153451

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '44b7363a78e7'
down_revision: Union[str, Sequence[str], None] = 'c7674810fbf3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column(
        "bookings",
        sa.Column(
            "idempotency_key",
            sa.String(128),
            nullable=True,
        ),
    )

    op.add_column(
        "bookings",
        sa.Column(
            "request_hash",
            sa.String(64),
            nullable=True,
        ),
    )

    op.add_column(
        "bookings",
        sa.Column(
            "idempotency_response",
            postgresql.JSONB(none_as_null=True),
            nullable=True,
        ),
    )

    op.create_unique_constraint(
        "uq_booking_user_idempotency_key",
        "bookings",
        ["created_by", "idempotency_key"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_booking_user_idempotency_key",
        "bookings",
        type_="unique",
    )

    op.drop_column("bookings", "idempotency_response")
    op.drop_column("bookings", "request_hash")
    op.drop_column("bookings", "idempotency_key")