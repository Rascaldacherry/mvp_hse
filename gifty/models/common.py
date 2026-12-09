import sqlalchemy as sa

from ..extensions import db
from ..types import UTCDateTime, utc_now


class CreatedAt:
    created_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)


class Timestamps(CreatedAt):
    updated_at = db.Column(UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now)


def owned_foreign_key(target):
    return db.ForeignKey(target, ondelete="CASCADE")


def actor_constraints():
    return (
        sa.CheckConstraint(
            "(user_id IS NOT NULL AND guest_session_id IS NULL) OR "
            "(user_id IS NULL AND guest_session_id IS NOT NULL)",
            name="one_actor",
        ),
        sa.CheckConstraint("recipient_id IS NULL OR user_id IS NOT NULL", name="recipient_owner"),
        sa.ForeignKeyConstraint(
            ["recipient_id", "user_id"], ["recipients.id", "recipients.user_id"],
            deferrable=True, initially="DEFERRED",
        ),
    )


def amount_range(minimum, maximum):
    return sa.CheckConstraint(
        f"({minimum} IS NULL OR {minimum} >= 0) AND "
        f"({maximum} IS NULL OR {maximum} >= 0) AND "
        f"({minimum} IS NULL OR {maximum} IS NULL OR {minimum} <= {maximum})",
        name=f"{minimum}_range",
    )


def percent(column):
    return sa.CheckConstraint(f"{column} BETWEEN 0 AND 100", name=f"{column}_range")
