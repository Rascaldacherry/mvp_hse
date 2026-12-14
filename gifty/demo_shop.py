"""Demo settlement and promotion events. No payment gateway or real money."""
import json
import re
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from flask import jsonify, request
from sqlalchemy.exc import IntegrityError

from .analytics import EventType, track_event
from .auth import accounts, current_session
from .extensions import db
from .models import AnalyticsEvent, User, UserSession
from .types import utc_now

PRICES = json.loads(Path(__file__).with_name("demo_prices.json").read_text("utf8"))
PACKS = {10: 149, 30: 349, 100: 899}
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
    return jsonify(promotions=promotions, sales=sales, rate=RATE)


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
    if action == "tokens":
        count = data.get("count")
        if type(count) is not int or count not in PACKS:
            return jsonify(error="Выберите пакет."), 400
        version = user.workspace_version or 0
        workspace = dict(user.workspace or dict(cart=[], wish=[], saved=[], history=[], tokens=10))
        workspace["tokens"] += count
        if data.get("version") != version or not db.session.execute(db.update(User).where(
            User.id == uid, User.workspace_version == user.workspace_version
        ).values(workspace=workspace, workspace_version=version+1)).rowcount:
            return jsonify(error="Баланс изменился. Обновите страницу."), 409
        track_event(EventType.TOKENS_PURCHASED, user_id=uid,
                    properties=dict(demo=True, count=count, rubles=PACKS[count]))
        result = dict(balance=workspace["tokens"], version=version+1)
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
