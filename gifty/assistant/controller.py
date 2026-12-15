import sqlalchemy as sa
from flask import Blueprint, current_app, jsonify, render_template, request, session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge

from ..analytics import EventType, log_event, track_event
from ..extensions import db
from ..models import AIConversation, AIMessage, AnalyticsEvent, GiftRequest, Recipient, User, UserSession
from ..services import create_gift_request, get_owned, new_guest_session, owned_query, recipient_snapshot
from ..types import utc_now
from .model import ModelError
from .service import respond
from .tools import QUESTIONS, budget_ceiling, skips_question


assistant = Blueprint("assistant", __name__)
MARKETPLACE_NAMES = {"wb": "Wildberries", "ozon": "Ozon", "avito": "Авито", "yandex": "Яндекс Маркет"}


def error(code, message, status):
    return jsonify(error={"code": code, "message": message}), status


@assistant.before_request
def check_request():
    if request.method == "GET":
        return
    if not current_app.secret_key:
        return error("configuration", "Для сессий чата настройте SECRET_KEY.", 503)
    if not request.is_json:
        return error("unsupported_media_type", "Ожидается application/json.", 415)
    request.max_content_length = 24 * 1024
    try:
        if not isinstance(request.get_json(), dict):
            raise BadRequest()
    except RequestEntityTooLarge:
        return error("payload_too_large", "Максимальный размер запроса — 24 КБ.", 413)
    except BadRequest:
        return error("invalid_request", "Ожидается JSON-объект.", 400)


@assistant.after_request
def private_response(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@assistant.errorhandler(SQLAlchemyError)
def database_error(exc):
    db.session.rollback()
    return error("database_unavailable", "Не удалось открыть диалог. Проверьте БД и миграции.", 503)


@assistant.errorhandler(LookupError)
def missing_record(exc):
    return error("not_found", "Диалог или получатель недоступен.", 404)


def current_session():
    identity = session.get("assistant")
    if not identity:
        return None
    record = db.session.get(UserSession, identity["id"])
    if (record is None or record.ended_at or record.started_at.isoformat() != identity["started"]
            or (record.user_id and not record.user.is_active)):
        return None
    return record


def remember(record):
    session["assistant"] = {"id": record.id, "started": record.started_at.isoformat()}


def personalization(user):
    return bool(user and user.settings and user.settings.ai_personalization_enabled)


@assistant.get("/assistant")
def chat_page():
    record = current_session()
    user = record.user if record else None
    profiles = []
    if personalization(user):
        profiles = db.session.scalars(owned_query(Recipient, user_id=user.id).order_by(Recipient.name)).all()
    return render_template("assistant.html", user=user, profiles=profiles,
                           personalization=personalization(user),
                           marketplaces=list(current_app.extensions["product_search"].providers),
                           names=MARKETPLACE_NAMES)


@assistant.post("/api/v1/assistant/session")
def login():
    body = request.get_json()
    if (body.keys() != {"username", "password"}
            or any(not isinstance(value, str) or not value.strip() for value in body.values())):
        return error("invalid_request", "Введите логин и пароль.", 400)
    user = db.session.scalar(sa.select(User).where(User.username == body["username"].strip().lower()))
    if not user or not user.is_active or not user.check_password(body["password"]):
        return error("invalid_credentials", "Неверный логин или пароль.", 401)
    previous = current_session()
    if previous:
        previous.ended_at = utc_now()
    record = UserSession(user=user)
    db.session.add(record)
    db.session.commit()
    remember(record)
    return jsonify(status="ok")


@assistant.delete("/api/v1/assistant/session")
def logout():
    record = current_session()
    if record:
        record.ended_at = utc_now()
        db.session.commit()
    session.pop("assistant", None)
    return jsonify(status="ok")


def profile_context(recipient_id, record):
    if not recipient_id:
        return {}
    if not record or not personalization(record.user):
        raise LookupError
    recipient = get_owned(Recipient, recipient_id, user_id=record.user_id)
    profile = recipient_snapshot(recipient)
    profile.pop("city")
    profile["description"] = recipient.description
    if recipient.birth_date:
        born = recipient.birth_date
        today = utc_now().date()
        profile["age"] = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    return profile


def owner(record):
    if not record:
        raise LookupError
    if record.user_id:
        return {"user_id": record.user_id}
    return {"guest_session_id": record.id}


def history_for(conversation):
    messages = db.session.scalars(sa.select(AIMessage).where(
        AIMessage.conversation_id == conversation.id, AIMessage.role.in_(("user", "assistant")),
    ).order_by(AIMessage.id)).all()
    return [{"role": message.role, "content": message.content} for message in messages]


def chat_gift_request(record, conversation_id):
    return db.session.scalar(owned_query(GiftRequest, **owner(record)).where(
        GiftRequest.conversation_id == conversation_id,
        GiftRequest.structured_requirements["source"].as_string() == "assistant",
    ))


def track_chat_progress(record, conversation, history, answer, started_at):
    """Record the first result and enable rating on that reply."""
    gift_request = chat_gift_request(record, conversation.id)
    if gift_request and gift_request.status == "completed":
        return False

    requirements = dict(gift_request.structured_requirements) if gift_request else {"source": "assistant"}
    if skips_question(history) and history[-2]["content"] == QUESTIONS["interests"]:
        requirements["interests_unknown"] = True
    budget = budget_ceiling(history)
    if budget is not None and budget > 2**63 - 1:
        budget = None
    properties = {"source": "assistant", "budget_max_kopecks": budget}
    if requirements.get("interests_unknown") is True:
        properties["interests_unknown"] = True
    event_context = {
        "user_id": record.user_id, "session_id": record.id,
        "entity_type": "ai_conversation", "entity_id": conversation.id,
    }
    if gift_request is None:
        gift_request = create_gift_request(
            **owner(record), conversation_id=conversation.id, input_method="text", status="processing",
            budget_max=budget, structured_requirements=requirements,
        )
        db.session.flush()
        track_event(EventType.GIFT_SEARCH_STARTED, **event_context, gift_request_id=gift_request.id,
                    properties=properties, occurred_at=started_at)
    else:
        gift_request.budget_max = budget
        gift_request.structured_requirements = requirements
    if answer["status"] == "recommendations":
        gift_request.status = "completed"
        gift_request.completed_at = utc_now()
        track_event(EventType.IDEAS_GENERATED, **event_context, gift_request_id=gift_request.id,
                    properties={**properties, "recommendation_count": len(answer["recommendations"])})
        return True
    return False


@assistant.post("/api/v1/assistant/feedback")
def feedback():
    body = request.get_json()
    conversation_id = body.get("conversation_id")
    rating = body.get("rating")
    if (body.keys() != {"conversation_id", "rating"}
            or type(conversation_id) is not int or not 1 <= conversation_id <= 2**31 - 1
            or type(rating) is not int or not 1 <= rating <= 5):
        return error("invalid_feedback", "Выберите оценку от 1 до 5.", 400)
    record = current_session()
    get_owned(AIConversation, conversation_id, **owner(record))
    gift_request = chat_gift_request(record, conversation_id)
    if not gift_request or gift_request.status != "completed":
        return error("feedback_unavailable", "Оценка доступна после выдачи рекомендаций.", 409)

    event_id = f"assistant-feedback-{gift_request.id}"
    saved_rating = sa.select(AnalyticsEvent).where(
        AnalyticsEvent.event_id == event_id, AnalyticsEvent.gift_request_id == gift_request.id,
        AnalyticsEvent.event_type == EventType.FEEDBACK_SUBMITTED,
    )
    event = db.session.scalar(saved_rating)
    if event is None:
        try:
            event = log_event(
                EventType.FEEDBACK_SUBMITTED, event_id=event_id, user_id=record.user_id,
                session_id=record.id, gift_request_id=gift_request.id,
                entity_type="ai_conversation", entity_id=conversation_id,
                properties={"source": "assistant", "rating": rating, "scale": 5},
            )
        except IntegrityError:
            event = db.session.scalar(saved_rating)
            if event is None:
                raise
    return jsonify(rating=event.properties["rating"])


@assistant.post("/api/v1/assistant/chat")
def chat():
    body = request.get_json()
    message = body.get("message")
    if (body.keys() - {"message", "conversation_id", "recipient_id"}
            or not isinstance(message, str) or not message.strip() or len(message) > 4000
            or any(type(body[key]) is not int or not 1 <= body[key] <= 2**31 - 1
                   for key in ("conversation_id", "recipient_id") if key in body)):
        return error("invalid_request", "Проверьте параметры и текст сообщения (до 4000 символов).", 400)
    record = current_session()
    conversation_id = body.get("conversation_id")
    recipient_id = body.get("recipient_id")
    history = []
    if conversation_id:
        conversation = get_owned(AIConversation, conversation_id, **owner(record))
        if conversation.status != "active" or recipient_id and recipient_id != conversation.recipient_id:
            return error("conflict", "Для другого получателя начните новый диалог.", 409)
        recipient_id = conversation.recipient_id
        version = conversation.updated_at
        history = history_for(conversation)
    profile = profile_context(recipient_id, record)
    history.append({"role": "user", "content": message.strip()})
    if sum(len(entry["content"]) for entry in history) > 20000:
        return error("conversation_full", "Диалог слишком длинный. Начните новый.", 409)

    # Release the DB connection while the local model and marketplaces are working.
    had_session = record is not None
    started_at = utc_now()
    db.session.remove()
    model = current_app.extensions["assistant_model"]
    try:
        answer = respond(model, current_app.extensions["product_search"],
                         current_app.config["PRODUCT_SEARCH_LIMIT"], history, profile)
    except ModelError as exc:
        if str(exc) == "model_unavailable":
            return error("model_unavailable", "Проверьте запуск локальной модели и размер её контекста.", 503)
        return error("invalid_model_response", "Не удалось проверить ответ модели. Повторите запрос.", 502)
    if answer["status"] == "error":
        return jsonify(answer), 502

    record = current_session()
    if had_session and not record:
        raise LookupError
    if recipient_id:
        profile_context(recipient_id, record)
    if not record:
        record = new_guest_session()
        db.session.flush()
    if conversation_id:
        conversation = get_owned(AIConversation, conversation_id, **owner(record))
        updated = db.session.execute(sa.update(AIConversation).where(
            AIConversation.id == conversation_id, AIConversation.updated_at == version,
            AIConversation.status == "active", AIConversation.recipient_id == recipient_id,
        ).values(updated_at=utc_now()))
        if updated.rowcount != 1:
            db.session.rollback()
            return error("conflict", "Диалог изменился. Повторите сообщение.", 409)
    else:
        conversation = AIConversation(**owner(record), recipient_id=recipient_id)
        db.session.add(conversation)
    summary = [answer["message"]]
    for pick in answer["recommendations"]:
        summary.append(f"{pick['product']['title']} — {pick['reason']}")
    db.session.add_all([
        AIMessage(conversation=conversation, role="user", content=message.strip()),
        AIMessage(conversation=conversation, role="assistant", content="\n".join(summary),
                  model_name=model.model[:100]),
    ])
    db.session.flush()
    if track_chat_progress(record, conversation, history, answer, started_at):
        answer["feedback_available"] = True
    answer["conversation_id"] = conversation.id
    db.session.commit()
    remember(record)
    return jsonify(answer)
