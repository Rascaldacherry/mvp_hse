"""Demo settlement and promotion events. No payment gateway or real money."""
import json
from copy import deepcopy
from secrets import compare_digest, token_urlsafe
import re
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from flask import jsonify, request
from sqlalchemy.exc import IntegrityError

from .analytics import EventType, track_event
from .auth import accounts, current_session, settlement_workspace
from .extensions import db
from .membership import PACKS, PLANS, SPECIALS, apply_action, membership_view, wish_id
from .models import AnalyticsEvent, User, UserSession
from .types import utc_now

PRICES = json.loads(Path(__file__).with_name("demo_prices.json").read_text("utf8"))
AD = "demo_promotion"
RATE = 10


def events(kind):
    return db.select(AnalyticsEvent).filter_by(event_type=kind)


@accounts.get("/api/demo")
def dashboard():
    session = current_session()
    user = session.user if session and session.user.is_active else None
    promotions, sales = {}, {}
    now = utc_now()
    for event in db.session.scalars(events(AD).where(AnalyticsEvent.occurred_at > now - timedelta(days=1))):
        item = event.properties["item"]
        promotions[item] = max(promotions.get(item, 0), int((event.occurred_at + timedelta(days=1)).timestamp()*1000))
    if user and user.role == "seller":
        delivered = events(EventType.ORDER_DELIVERED).where(AnalyticsEvent.event_id.like("demo-done-%"))
        for event in db.session.scalars(delivered):
            for shop, amount in event.properties["goods"].items():
                sales[shop] = sales.get(shop, 0) + amount
    return jsonify(promotions=promotions, sales=sales, rate=RATE, plans=PLANS, specials=SPECIALS, packs=PACKS)


@accounts.post("/api/demo/<action>")
def simulate(action):
    request.max_content_length = 8192
    if not request.is_json or request.headers.get("X-Gifty") != "1":
        return jsonify(error="Недопустимый запрос."), 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Проверьте данные."), 400
    session = current_session()
    user = session.user if session and session.user.is_active else None
    uid = user.id if user else None
    if data.get("owner") != uid or (not user and action not in ("order", "complete")):
        return jsonify(error="Обновите страницу и войдите в свой аккаунт."), 401
    result = {}
    if action in ("tokens", "plan", "renew", "special", "share", "unshare", "peek", "quest", "memory", "watch"):
        version = user.workspace_version or 0
        if data.get("version") != version:
            return jsonify(error="Профиль изменился. Обновите страницу."), 409
        workspace = settlement_workspace(user)
        try:
            if action == "watch":
                account = workspace["membership"]
                key = data.get("key")
                if (not isinstance(key, str) or key not in PRICES or not membership_view(workspace)["extended"]
                        or account.get("plan") not in ("experienced", "master")):
                    raise ValueError("Отслеживание недоступно.")
                watched = account.setdefault("watched", {})
                if key in watched:
                    del watched[key]
                else:
                    watched[key] = PRICES[key][1]
            else:
                apply_action(workspace, action, {"key": "", **data})
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        if not db.session.execute(db.update(User).where(
            User.id == uid, User.workspace_version == user.workspace_version
        ).values(workspace=workspace, workspace_version=version+1)).rowcount:
            return jsonify(error="Профиль изменился. Обновите страницу."), 409
        if action in ("plan", "tokens", "special", "renew", "peek", "quest"):
            entry = workspace["membership"]["log"][0]
            track_event(EventType.TOKENS_PURCHASED if entry["amount"] > 0 else "membership_operation",
                        user_id=uid, properties=dict(demo=True, action=action, count=entry["amount"], rubles=entry["rubles"]))
        benefits = membership_view(workspace)
        result = dict(extended=benefits["extended"], membership=benefits, balance=workspace["tokens"], version=version+1)
    elif action == "promote":
        if user.role != "seller":
            return jsonify(error="Только для продавцов."), 403
        item = data.get("item")
        if not isinstance(item, str) or item not in PRICES:
            return jsonify(error="Выберите товар."), 400
        active = events(AD).where(AnalyticsEvent.occurred_at > utc_now() - timedelta(days=1))
        if any(e.properties["item"] == item for e in db.session.scalars(active)):
            return jsonify(error="Этот товар уже продвигается."), 409
        track_event(AD, user_id=uid, properties=dict(item=item, rubles=99))
    elif action in ("order", "complete"):
        key = data.get("key")
        if not isinstance(key, str) or not re.fullmatch("[a-f0-9]{32}", key):
            return jsonify(error="Неверный номер заказа."), 400
        if action == "order":
            lines = data.get("lines")
            if not isinstance(lines, dict) or not lines:
                return jsonify(error="Корзина пуста."), 400
            goods = {}
            for item, qty in lines.items():
                if item not in PRICES or type(qty) is not int or not 1 <= qty <= 99:
                    return jsonify(error="Проверьте корзину."), 400
                shop, amount = PRICES[item]
                goods[shop] = goods.get(shop, 0) + amount * qty
            sid = None
            if not user:
                guest = UserSession(guest_id=uuid4().hex)
                db.session.add(guest)
                db.session.flush()
                sid = guest.id
            track_event(EventType.ORDER_CONFIRMED, event_id="demo-order-"+key,
                        user_id=uid, session_id=sid, properties=dict(demo=True, goods=goods))
        else:
            order = db.session.scalar(events(EventType.ORDER_CONFIRMED).filter_by(event_id="demo-order-"+key))
            if not order or order.user_id != uid:
                return jsonify(error="Заказ не найден."), 404
            goods = order.properties["goods"]
            track_event(EventType.ORDER_DELIVERED, event_id="demo-done-"+key,
                        user_id=uid, session_id=order.session_id,
                        properties=dict(demo=True, goods=goods, commission_kopecks=sum(goods.values())*RATE))
    else:
        return jsonify(error="Неизвестная операция."), 404
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if action != "complete":
            return jsonify(error="Операция уже выполнена."), 409
    return jsonify(result)


@accounts.post("/api/shared-wishes")
def shared_wishes():
    request.max_content_length = 2048
    if not request.is_json or request.headers.get("X-Gifty") != "1":
        return jsonify(error="Проверьте запрос."), 400
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or type(data.get("owner")) is not int or not 0 < data["owner"] < 2**63:
        return jsonify(error="Проверьте ссылку."), 400
    user = db.session.get(User, data["owner"])
    workspace = deepcopy(user.workspace or {}) if user and user.is_active else {}
    account = workspace.get("membership", {})
    token = data.get("share")
    if not isinstance(token, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{32}", token) or not compare_digest(
            token, account.get("share", "")):
        return jsonify(error="Ссылка на вишлист недоступна."), 404
    session = current_session()
    if session and session.user_id == user.id:
        return jsonify(error="Это ваш список. Откройте раздел «Вишлисты»."), 403
    items = {wish_id(item): item for item in workspace["wish"]}
    reservations = account.setdefault("reservations", {})
    result = {}
    if "item" in data:
        key = data["item"]
        if not isinstance(key, str) or key not in items:
            return jsonify(error="Желание уже удалено."), 404
        if data.get("cancel"):
            if key not in reservations or data["cancel"] != reservations[key]["receipt"]:
                return jsonify(error="Бронь может снять только даритель."), 403
            del reservations[key]
        else:
            if key in reservations:
                return jsonify(error="Этот подарок уже выбран. Обновите список."), 409
            result["receipt"] = token_urlsafe(24)
            reservations[key] = dict(receipt=result["receipt"], secret=data.get("secret") is True)
        if not db.session.execute(db.update(User).where(
            User.id == user.id, User.workspace_version == user.workspace_version
        ).values(workspace=workspace, workspace_version=(user.workspace_version or 0)+1)).rowcount:
            return jsonify(error="Список изменился. Обновите страницу."), 409
        db.session.commit()
    return jsonify(items=[dict(key=k, wish=v, booked=k in reservations) for k, v in items.items()], **result)
