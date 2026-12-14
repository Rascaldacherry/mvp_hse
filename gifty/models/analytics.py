import sqlalchemy as sa

from ..extensions import db
from ..types import UTCDateTime, utc_now
from .common import owned_foreign_key


class UserSession(db.Model):
    __tablename__ = "user_sessions"
    __table_args__ = (
        sa.CheckConstraint(
            "(user_id IS NOT NULL AND guest_id IS NULL) OR "
            "(user_id IS NULL AND guest_id IS NOT NULL)",
            name="one_actor",
        ),
        sa.CheckConstraint("ended_at >= started_at", name="duration"),
        sa.Index("ix_user_sessions_user_id_started_at", "user_id", "started_at"),
        sa.Index("ix_user_sessions_started_at", "started_at"),
        sa.Index("ix_session_token", "token_digest", unique=True),
    )

    id = db.Column(sa.Integer, primary_key=True)
    user_id = db.Column(owned_foreign_key("users.id"))
    guest_id = db.Column(sa.String(64), index=True)
    started_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)
    ended_at = db.Column(UTCDateTime())
    token_digest = db.Column(sa.String(64))
    device_type = db.Column(sa.String(32))
    traffic_source = db.Column(sa.String(80))
    utm_source = db.Column(sa.String(120))
    utm_medium = db.Column(sa.String(120))
    utm_campaign = db.Column(sa.String(120))

    user = db.relationship("User")


class AnalyticsEvent(db.Model):
    __tablename__ = "analytics_events"
    __table_args__ = (
        sa.CheckConstraint(
            "(entity_type IS NULL AND entity_id IS NULL) OR "
            "(entity_type IS NOT NULL AND entity_id IS NOT NULL)",
            name="entity_pair",
        ),
        sa.Index("ix_analytics_events_event_type_occurred_at", "event_type", "occurred_at"),
        sa.Index("ix_analytics_events_session_id_event_type_occurred_at", "session_id", "event_type", "occurred_at"),
        sa.Index("ix_analytics_events_gift_request_id_event_type_occurred_at",
                 "gift_request_id", "event_type", "occurred_at"),
    )

    id = db.Column(sa.Integer, primary_key=True)
    event_id = db.Column(sa.String(64), nullable=False, unique=True)
    user_id = db.Column(owned_foreign_key("users.id"), index=True)
    session_id = db.Column(owned_foreign_key("user_sessions.id"))
    gift_request_id = db.Column(owned_foreign_key("gift_requests.id"))
    event_type = db.Column(sa.String(64), nullable=False)
    entity_type = db.Column(sa.String(64))
    entity_id = db.Column(sa.Integer)
    properties = db.Column(sa.JSON(none_as_null=True))
    occurred_at = db.Column(UTCDateTime(), nullable=False, default=utc_now, index=True)

    user = db.relationship("User")
    session = db.relationship("UserSession")
    gift_request = db.relationship("GiftRequest")
