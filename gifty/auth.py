import re
from collections import deque
from copy import deepcopy
from datetime import date, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from threading import Lock
from time import monotonic
from urllib.parse import urlsplit

from flask import Blueprint, current_app, jsonify, request, send_from_directory, session
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from .account_mail import deliver, local_mail
from .analytics import EventType, track_event
from .extensions import db
from .membership import membership_view, record as record_change, rights, wish_id
from .models import User, UserSession, UserSettings
from .types import utc_now


accounts = Blueprint("accounts", __name__)
COOKIE = "gifty_session"
LIFETIME = timedelta(days=7)
dummy_hash = generate_password_hash(token_urlsafe())


@accounts.get("/")
def room():
    return static("index.html")


# Keep /api/... out of the prototype's static routes, including disabled development APIs.
@accounts.get("/<filename>")
def static(filename):
    return send_from_directory("../prototype", filename)


@accounts.get("/fonts/<path:filename>")
def fonts(filename):
    return send_from_directory("../prototype/fonts", filename)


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


WELCOME_TOKENS = 5000


def room_workspace(user):
    """Apply the legacy welcome difference until the next versioned save."""
    if not user.workspace:
        return None
    data = dict(user.workspace)
    if not data.pop("welcome5000", False):
        data["tokens"] += WELCOME_TOKENS - 5
    data.pop("extended", None)
    data.pop("membership", None)
    return data


def settlement_workspace(user):
    previous = user.workspace or {}
    data = room_workspace(user) or dict(cart=[], wish=[], saved=[], history=[], tokens=WELCOME_TOKENS)
    data.update(welcome5000=True, extended=bool(previous.get("extended")),
                membership=deepcopy(previous.get("membership", {})))
    return data


def profile(user):
    settings = user.settings
    return dict(email=user.email, verified=user.email_verified, workspace=room_workspace(user),
                extended=rights(user.workspace or {})["extended"], membership=membership_view(user.workspace or {}),
                version=user.workspace_version or 0, id=user.id, name=user.first_name or user.username, role=user.role,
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
    return jsonify(profile=profile(user) if user and user.is_active else None, localMail=local_mail())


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


@accounts.post("/api/<any(register,login,logout,gender,edit,password,forgot,reset,send,verify):action>")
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
        session.pop("assistant", None)
        response.delete_cookie(COOKIE)
        return response

    if action in ("forgot", "reset", "password", "send", "verify", "edit"):
        return manage(action, data, record)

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
    if not valid_email(email):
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
        if len(password) < 8:
            return jsonify(error="Нужно минимум 8 символов в пароле."), 400
        user = User(email=email, username=token_urlsafe(24), first_name=name, role=role,
                    settings=UserSettings(city=city, age=int(age), gender=gender))
        user.workspace = dict(cart=[], wish=[], saved=[], history=[], tokens=0, welcome5000=True)
        record_change(user.workspace, "Приветственный бонус", WELCOME_TOKENS)
        user.set_password(password)
        db.session.add(user)
        try:
            db.session.flush()
        except IntegrityError:
            db.session.rollback()
            return jsonify(error="Этот адрес уже зарегистрирован. Попробуйте войти."), 409
        issue_code(user, email, False)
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
    session.pop("assistant", None)
    response.set_cookie(COOKIE, token, max_age=LIFETIME, httponly=True, samesite="Lax",
                        secure=current_app.config["APP_ENV"] != "development" or request.is_secure)
    return response


def valid_email(email):
    return len(email) <= 254 and re.fullmatch(r"[^@\s<>,;:]+@[^@\s<>,;:]+\.[^@\s<>,;:]+", email)


def challenge_key(email, reset, code):
    return digest(f"{reset}:{email}:{code}")


def issue_code(user, email, reset):
    code = token_urlsafe(16)
    try:
        deliver(email, code, reset)
    except (OSError, KeyError, ValueError):
        current_app.logger.warning("Account mail unavailable")
        return False
    user.challenge = challenge_key(email, reset, code)
    user.challenge_until = utc_now() + timedelta(minutes=15)
    return True


def manage(action, data, record):
    public = action in ("forgot", "reset")
    if not public and (not record or not record.user.is_active):
        return jsonify(error="Войдите снова."), 401
    if throttled():
        return jsonify(error="Повторите через минуту."), 429
    email = data.get("email", "").strip().lower()
    user = None if public else record.user
    if action == "edit":
        name, city = (data.get(k, "").strip() for k in ("name", "city"))
        age = data.get("age", "")
        if not (1 <= len(name) <= 100 and 1 <= len(city) <= 120
                and re.fullmatch("[0-9]{1,3}", age) and 1 <= int(age) <= 120):
            return jsonify(error="Проверьте имя, возраст и город."), 400
        if not user.settings:
            user.settings = UserSettings()
        user.first_name, user.settings.city, user.settings.age = name, city, int(age)
    elif action == "password":
        if not user.check_password(data.get("current", "")):
            return jsonify(error="Проверьте текущий пароль."), 400
    else:
        if not valid_email(email):
            return jsonify(error="Проверьте почту."), 400
        if public:
            user = db.session.scalar(db.select(User).filter_by(email=email, is_active=True))
        elif email != user.email and not user.check_password(data.get("current", "")):
            return jsonify(error="Для смены почты введите текущий пароль."), 400
        if action in ("forgot", "send"):
            if user and not issue_code(user, email, public) and not public:
                return jsonify(error="Не удалось отправить письмо. Повторите позже."), 503
            db.session.commit()
            return jsonify(sent=True)
        key = challenge_key(email, public, data.get("code", "").strip())
        if not user or not db.session.execute(
            db.update(User).where(User.id == user.id, User.challenge == key,
                                  User.challenge_until > utc_now())
            .values(challenge=None, challenge_until=None)
            .execution_options(synchronize_session=False)
        ).rowcount:
            return jsonify(error="Код неверный или устарел. Запросите новый."), 400
        user.email_verified = True
        user.email = email

    if action in ("password", "reset"):
        password = data.get("password", "")
        if not password.strip() or not 8 <= len(password) <= 128:
            db.session.rollback()
            return jsonify(error="Введите от 8 до 128 символов."), 400
        user.set_password(password)
        user.challenge = user.challenge_until = None
        db.session.execute(db.update(UserSession).where(
            UserSession.user_id == user.id, UserSession.ended_at.is_(None)
        ).values(ended_at=utc_now(), token_digest=None))
        db.session.commit()
        response = jsonify(profile=None)
        session.pop("assistant", None)
        response.delete_cookie(COOKIE)
        return response
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="Этот адрес уже используется."), 409
    return jsonify(profile=profile(user))


def valid_wish(item):
    if isinstance(item, str):
        return len(item) <= 100
    if not (isinstance(item, dict) and set(item) == {"title", "url"}
            and isinstance(item["title"], str) and len(item["title"]) <= 100
            and isinstance(item["url"], str) and 0 < len(item["url"]) <= 4096):
        return False
    url = item["url"]
    if re.search(r"[\\\s\x00-\x1f\x7f]", url):
        return False
    try:
        parts = urlsplit(url)
        return bool(parts.scheme in ("https", "http") and parts.hostname and "." in parts.hostname
                    and parts.username is None and parts.port != 0)
    except ValueError:
        return False


def valid_calendar_events(events):
    if not isinstance(events, list) or len(events) > 500:
        return False
    seen = set()
    for event in events:
        if not (isinstance(event, dict) and set(event) == {"id", "title", "date", "annual", "birthday"}
                and isinstance(event["id"], str) and re.fullmatch(r"p[a-f0-9]{32}", event["id"])
                and event["id"] not in seen and isinstance(event["title"], str)
                and event["title"].strip() and len(event["title"]) <= 80
                and isinstance(event["date"], str) and re.fullmatch(r"[1-9][0-9]{3}-[0-9]{2}-[0-9]{2}", event["date"])
                and isinstance(event["annual"], bool) and isinstance(event["birthday"], bool)):
            return False
        try:
            date.fromisoformat(event["date"])
        except ValueError:
            return False
        seen.add(event["id"])
    return True


@accounts.post("/api/workspace")
def save_workspace():
    request.max_content_length = 512 * 1024
    if request.headers.get("X-Gifty") != "1":
        return jsonify(error="Недопустимый запрос."), 403
    record = current_session()
    if not record or not record.user.is_active:
        return jsonify(error="Войдите снова."), 401
    data = request.get_json()
    if not isinstance(data, dict) or data.get("owner") != record.user_id:
        return jsonify(error="Аккаунт изменился."), 409
    user = record.user
    version = user.workspace_version or 0
    workspace = data.get("workspace")
    if data.get("version") != version:
        return jsonify(error="Обновите страницу."), 409

    def strings(values, limit):
        return isinstance(values, list) and all(isinstance(s, str) and len(s) <= limit for s in values)

    if not (isinstance(workspace, dict)
            and valid_calendar_events(workspace.get("events", []))
            and set(workspace) - {"events"} == {"cart", "wish", "saved", "tokens", "history"}
            and all(strings(workspace[k], 100) for k in ("cart", "saved"))
            and isinstance(workspace["wish"], list) and all(map(valid_wish, workspace["wish"]))
            and type(workspace["tokens"]) is int and 0 <= workspace["tokens"] <= (room_workspace(user) or {"tokens": WELCOME_TOKENS})["tokens"]
            and isinstance(workspace["history"], list)
            and all(isinstance(h, dict) and strings(h.get("ids"), 100)
                    and strings([h.get("text")], 400) for h in workspace["history"])):
        return jsonify(error="Проверьте данные."), 400
    if "events" not in workspace and "events" in (user.workspace or {}):
        workspace["events"] = user.workspace["events"]
    previous = user.workspace or {}
    workspace.update(welcome5000=True, extended=bool(previous.get("extended")),
                     membership=deepcopy(previous.get("membership", {})))
    reservations = workspace["membership"].get("reservations", {})
    if reservations:
        ids = {wish_id(item) for item in workspace["wish"]}
        workspace["membership"]["reservations"] = {k: v for k, v in reservations.items() if k in ids}
    balance = (room_workspace(user) or {"tokens": WELCOME_TOKENS})["tokens"]
    if balance > workspace["tokens"]:
        amount = workspace["tokens"] - balance
        workspace["tokens"] = balance
        record_change(workspace, "Расширенный подбор" if amount == -100 else "Списание", amount)
    changed = db.session.execute(db.update(User).where(
        User.id == user.id, User.workspace_version == user.workspace_version
    ).values(workspace=workspace, workspace_version=version + 1))
    if not changed.rowcount:
        return jsonify(error="Обновите страницу."), 409
    db.session.commit()
    return jsonify(version=version + 1, membership=membership_view(workspace))
