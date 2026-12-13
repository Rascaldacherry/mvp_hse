"""Small, shared interface for recording product analytics events."""

from uuid import uuid4

from .extensions import db
from .services import record_event


class EventType:
    """Event names used by current and planned product flows."""

    SESSION_STARTED = "session_started"
    USER_REGISTERED = "user_registered"
    RECIPIENT_CREATED = "recipient_created"
    GIFT_SEARCH_STARTED = "gift_search_started"
    QUIZ_COMPLETED = "quiz_completed"
    AI_REQUEST_SENT = "ai_request_sent"
    IDEAS_GENERATED = "ideas_generated"
    PRODUCT_VIEWED = "product_viewed"
    PRODUCT_CLICKED = "product_clicked"
    PRODUCT_SAVED = "product_saved"
    MARKETPLACE_OUTBOUND_CLICKED = "marketplace_outbound_clicked"
    SELLER_CHECKOUT_CLICKED = "seller_checkout_clicked"
    TOKENS_PURCHASED = "tokens_purchased"
    WISHLIST_CREATED = "wishlist_created"
    SECRET_SANTA_CREATED = "secret_santa_created"
    ORDER_CONFIRMED = "order_confirmed"
    ORDER_DELIVERED = "order_delivered"
    FEEDBACK_SUBMITTED = "feedback_submitted"
    RECOMMENDATION_FEEDBACK_SUBMITTED = "recommendation_feedback_submitted"
    IDEAS_REGENERATED = "ideas_regenerated"


def track_event(
    event_type,
    *,
    user_id=None,
    session_id=None,
    gift_request_id=None,
    entity_type=None,
    entity_id=None,
    properties=None,
    occurred_at=None,
    event_id=None,
):
    """Queue one analytics event in the current SQLAlchemy transaction.

    Feature code can use this helper without constructing AnalyticsEvent rows.
    Pass the same ``event_id`` again when retrying delivery; otherwise a unique
    ID is generated automatically. The caller still owns transaction commits.
    """
    if not isinstance(event_type, str) or not event_type.strip():
        raise ValueError("event_type must be a non-empty string.")
    if properties is not None and not isinstance(properties, dict):
        raise ValueError("properties must be a dictionary or None.")
    if event_id is not None and (not isinstance(event_id, str) or not event_id.strip()):
        raise ValueError("event_id must be a non-empty string or None.")

    fields = {
        "event_id": event_id if event_id is not None else uuid4().hex,
        "event_type": event_type.strip(),
        "user_id": user_id,
        "session_id": session_id,
        "gift_request_id": gift_request_id,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "properties": properties,
    }
    if occurred_at is not None:
        fields["occurred_at"] = occurred_at
    return record_event(**fields)


def log_event(
    event_type,
    *,
    user_id=None,
    session_id=None,
    gift_request_id=None,
    entity_type=None,
    entity_id=None,
    properties=None,
    occurred_at=None,
    event_id=None,
):
    """Persist a standalone analytics event immediately.

    Use this when the event is not part of a larger business transaction.
    For events that must commit or roll back with a business action, use
    ``track_event`` and let the caller commit that transaction.
    """
    event = track_event(
        event_type,
        user_id=user_id,
        session_id=session_id,
        gift_request_id=gift_request_id,
        entity_type=entity_type,
        entity_id=entity_id,
        properties=properties,
        occurred_at=occurred_at,
        event_id=event_id,
    )
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return event
