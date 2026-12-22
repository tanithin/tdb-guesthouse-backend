"""prevent overlapping room bookings

Revision ID: c7674810fbf3
Revises: 24751877ecba
Create Date: 2026-12-22 10:02:24.502770

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c7674810fbf3'
down_revision: Union[str, Sequence[str], None] = '24751877ecba'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.execute(
        "CREATE EXTENSION IF NOT EXISTS btree_gist"
    )

    op.add_column(
        "booking_rooms",
        sa.Column(
            "check_in",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )

    op.add_column(
        "booking_rooms",
        sa.Column(
            "check_out",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )

    op.add_column(
        "booking_rooms",
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )

    # Backfill existing room allocations.
    op.execute("""
        UPDATE booking_rooms AS br
        SET
            check_in = b.check_in,
            check_out = b.check_out,
            is_active = (b.status = 'CONFIRMED')
        FROM bookings AS b
        WHERE br.booking_id = b.id
    """)

    op.alter_column(
        "booking_rooms", "check_in", nullable=False
    )

    op.alter_column(
        "booking_rooms", "check_out", nullable=False
    )

    op.create_check_constraint(
        "ck_booking_room_date_range",
        "booking_rooms",
        "check_out > check_in",
    )

    op.execute("""
        ALTER TABLE booking_rooms
        ADD CONSTRAINT ex_booking_room_overlap
        EXCLUDE USING gist (
            room_id WITH =,
            tstzrange(check_in, check_out, '[)') WITH &&
        )
        WHERE (is_active)
    """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE booking_rooms
        DROP CONSTRAINT ex_booking_room_overlap
    """)

    op.drop_constraint(
        "ck_booking_room_date_range",
        "booking_rooms",
        type_="check",
    )

    op.drop_column("booking_rooms", "is_active")
    op.drop_column("booking_rooms", "check_out")
    op.drop_column("booking_rooms", "check_in")