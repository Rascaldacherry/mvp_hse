from copy import deepcopy
from secrets import token_urlsafe

import sqlalchemy as sa
from flask import current_app
from sqlalchemy.orm import Session

from .extensions import db
from .models import (
    AIConversation, AnalyticsEvent, Favorite, GiftRequest, Recipient, User, UserSession, UserSettings,
)


def owned_query(model, *, user_id=None, guest_session_id=None):
    """Build a query using identity from the authenticated user or trusted guest session."""
    if model not in {Recipient, AIConversation, GiftRequest, Favorite, UserSettings}:
        raise ValueError("This model does not have a supported owner scope.")
    if (user_id is None) == (guest_session_id is None):
        raise ValueError("Supply exactly one actor.")
    if user_id is not None:
        return sa.select(model).where(model.user_id == user_id)
    if model in {AIConversation, GiftRequest}:
        return sa.select(model).join(model.guest_session).where(
            model.guest_session_id == guest_session_id,
            UserSession.guest_id.is_not(None),
        )
    raise ValueError("This model requires an authenticated user.")


def new_guest_session():
    session = UserSession(guest_id=token_urlsafe(32))
    db.session.add(session)
    return session


def get_owned(model, record_id, **actor):
    record = db.session.scalar(owned_query(model, **actor).where(model.id == record_id))
    if record is None:
        raise LookupError("Record not found.")
    return record


def recipient_snapshot(recipient):
    settings = recipient.user.settings
    return {
        "version": 1,
        "age_category": recipient.age_category,
        "relationship_type": recipient.relationship_type,
        "city": recipient.city,
        "preferred_budget_min": recipient.preferred_budget_min,
        "preferred_budget_max": recipient.preferred_budget_max,
        "preferred_budget_currency": settings.currency if settings else "RUB",
        "interests": [
            {"name": link.interest.name, "category": link.interest.category,
             "weight": link.weight, "confidence": link.confidence, "is_confirmed": link.is_confirmed}
            for link in sorted(recipient.interests, key=lambda link: link.interest_id)
        ],
        "preferences": [
            {"type": preference.preference_type, "value": preference.value,
             "is_positive": preference.is_positive}
            for preference in sorted(recipient.preferences, key=lambda preference: preference.id)
        ],
    }


def create_gift_request(
    *, user_id=None, guest_session_id=None, recipient_id=None, conversation_id=None,
    structured_requirements=None, **fields,
):
    if (user_id is None) == (guest_session_id is None):
        raise ValueError("Supply exactly one actor.")
    if guest_session_id is not None and db.session.scalar(sa.select(UserSession.id).where(
        UserSession.id == guest_session_id, UserSession.guest_id.is_not(None),
    )) is None:
        raise LookupError("Guest session not found.")
    if conversation_id is not None:
        get_owned(AIConversation, conversation_id, user_id=user_id, guest_session_id=guest_session_id)

    requirements = deepcopy(structured_requirements) if structured_requirements is not None else {}
    requirements.pop("recipient_snapshot", None)
    if recipient_id is not None:
        recipient = get_owned(Recipient, recipient_id, user_id=user_id)
        requirements["recipient_snapshot"] = recipient_snapshot(recipient)
    request = GiftRequest(
        user_id=user_id, guest_session_id=guest_session_id,
        recipient_id=recipient_id, conversation_id=conversation_id,
        structured_requirements=requirements, **fields,
    )
    db.session.add(request)
    return request


def record_event(
    *, event_id, event_type, user_id=None, session_id=None, gift_request_id=None, **fields,
):
    if user_id is None and session_id is None:
        raise ValueError("Supply a user or a session.")
    if session_id is not None:
        session = db.session.get(UserSession, session_id)
        if session is None or session.user_id != user_id:
            raise LookupError("Session not found.")
    if gift_request_id is not None:
        actor = {"user_id": user_id} if user_id is not None else {"guest_session_id": session_id}
        get_owned(GiftRequest, gift_request_id, **actor)
    event = AnalyticsEvent(
        event_id=event_id, event_type=event_type, user_id=user_id,
        session_id=session_id, gift_request_id=gift_request_id, **fields,
    )
    db.session.add(event)
    return event


def delete_recipient(recipient_id, *, user_id):
    recipient = get_owned(Recipient, recipient_id, user_id=user_id)
    for model in (AIConversation, GiftRequest):
        db.session.execute(sa.update(model).where(
            model.recipient_id == recipient_id, model.user_id == user_id,
        ).values(recipient_id=None))
    db.session.delete(recipient)


def delete_conversation(conversation_id, *, user_id=None, guest_session_id=None):
    actor = {"user_id": user_id, "guest_session_id": guest_session_id}
    conversation = get_owned(AIConversation, conversation_id, **actor)
    request_ids = owned_query(GiftRequest, **actor).with_only_columns(GiftRequest.id).where(
        GiftRequest.conversation_id == conversation_id,
    )
    db.session.execute(sa.update(GiftRequest).where(
        GiftRequest.id.in_(request_ids),
    ).values(conversation_id=None))
    db.session.delete(conversation)


def delete_account(*, user_id):
    """Delete an authenticated account in a dedicated transaction."""
    with Session(db.engine) as session, session.begin():
        user = session.get(User, user_id)
        if user is None:
            raise LookupError("Account not found.")
        session.delete(user)
    current_app.logger.info("account_deleted")
