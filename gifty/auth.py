import re
from collections import deque
from datetime import timedelta
from hashlib import sha256
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from .analytics import EventType, track_event
from .extensions import db
from .models import User, UserSession, UserSettings
from .types import utc_now


accounts = Blueprint("accounts", __name__, static_folder="../prototype", static_url_path="")
COOKIE = "gifty_session"
LIFETIME = timedelta(days=7)
dummy_hash = generate_password_hash(token_urlsafe())


@accounts.get("/")
def room():
    return accounts.send_static_file("index.html")


def digest(token):
    return sha256(token.encode()).hexdigest()


def current_session():
    token = request.cookies.get(COOKIE)
    if token:
        return db.session.scalar(db.select(UserSession).where(
            UserSession.token_digest == digest(token),
            UserSession.ended_at.is_(None),
            UserSession.started_at > utc_now() - LIFETIME,
        ))


def profile(user):
    settings = user.settings
    return dict(id=user.id, name=user.first_name or user.username, role=user.role,
                age=settings and settings.age, city=settings and settings.city,
                gender=settings and settings.gender)


def close_session(record):
    if record:
        record.ended_at = utc_now()
        record.token_digest = None


@accounts.after_request
def prevent_cache(response):
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@accounts.get("/api/session")
def session_info():
    record = current_session()
    user = record and record.user
    return jsonify(profile=profile(user) if user and user.is_active else None)


def throttled():
    # Local, per-process limit on expensive password operations.
    lock, attempts = current_app.extensions.setdefault("auth_attempts", (Lock(), deque()))
    now = monotonic()
    with lock:
        while attempts and attempts[0][0] < now - 60:
            attempts.popleft()
        if sum(ip == request.remote_addr for _, ip in attempts) >= 15:
            return True
        attempts.append((now, request.remote_addr))
    return False


@accounts.post("/api/<any(register,login,logout,gender):action>")
def change_account(action):
    request.max_content_length = 8192
    if not request.is_json or request.headers.get("X-Gifty") != "1":
        return jsonify(error="Недопустимый запрос."), 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not all(isinstance(v, str) and "\x00" not in v for v in data.values()):
        return jsonify(error="Проверьте поля формы."), 400
    record = current_session()
    if action == "logout":
        close_session(record)
        db.session.commit()
        response = jsonify(profile=None)
        response.delete_cookie(COOKIE)
        return response

    gender = data.get("gender")
    if action in ("register", "gender") and gender not in ("woman", "man"):
        return jsonify(error="Выберите пол."), 400
    if action == "gender":
        if not record or not record.user.is_active:
            return jsonify(error="Войдите снова."), 401
        user = record.user
        if not user.settings:
            user.settings = UserSettings()
        user.settings.gender = gender
        db.session.commit()
        return jsonify(profile=profile(user))

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify(error="Проверьте адрес электронной почты."), 400
    if not password.strip() or len(password) > 128:
        return jsonify(error="Проверьте пароль."), 400
    if throttled():
        return jsonify(error="Слишком много попыток. Попробуйте через минуту."), 429
    if action == "register":
        name, city = (data.get(key, "").strip() for key in ("name", "city"))
        age, role = data.get("age", ""), data.get("role")
        if role not in ("user", "seller") or not 1 <= len(name) <= 100 or not 1 <= len(city) <= 120:
            return jsonify(error="Проверьте роль, имя и город."), 400
        if not re.fullmatch("[0-9]{1,3}", age) or not 1 <= int(age) <= 120:
            return jsonify(error="Введите возраст от 1 до 120 лет."), 400
        if len(password) < 12:
            return jsonify(error="Нужно минимум 12 символов в пароле."), 400
        user = User(email=email, username=token_urlsafe(24), first_name=name, role=role,
                    settings=UserSettings(city=city, age=int(age), gender=gender))
        user.set_password(password)
        db.session.add(user)
        try:
            db.session.flush()
        except IntegrityError:
            db.session.rollback()
            return jsonify(error="Этот адрес уже зарегистрирован. Попробуйте войти."), 409
        track_event(EventType.USER_REGISTERED, user_id=user.id)
    else:
        user = db.session.scalar(db.select(User).where(User.email == email))
        valid = check_password_hash(user.password_hash if user else dummy_hash, password)
        if not user or not valid or not user.is_active:
            return jsonify(error="Неверная почта или пароль."), 401
    close_session(record)
    token = token_urlsafe(32)
    user.last_login_at = utc_now()
    db.session.add(UserSession(user=user, token_digest=digest(token)))
    db.session.commit()
    response = jsonify(profile=profile(user))
    response.set_cookie(COOKIE, token, max_age=LIFETIME, httponly=True, samesite="Lax",
                        secure=current_app.config["APP_ENV"] != "development" or request.is_secure)
    return response
