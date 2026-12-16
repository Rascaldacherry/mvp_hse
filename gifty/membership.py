"""Server-owned prototype benefits, anonymous reservations and token history."""
import hashlib
import json
from copy import deepcopy
from secrets import choice, token_urlsafe

from .types import utc_now

PACKS = {1000: 99, 3000: 249, 5000: 349, 10000: 549}
PLANS = {
    "detail": dict(name="Внимательный к деталям", days=30, price=149, renew=99, tokens=1000, quests=1, santa=10, people=3),
    "experienced": dict(name="Опытный даритель", days=90, price=349, renew=129, tokens=5000, quests=3, santa=25, people=10),
    "master": dict(name="Мастер подарков", days=180, price=599, renew=149, tokens=10000, quests=7, santa=50, people=None),
}
SPECIALS = {
    "winter": dict(name="Новогодний переполох", days=30, price=299, tokens=3000, quests=3, santa=30),
    "birthday": dict(name="У меня день рождения", days=14, price=149, tokens=1000, quests=0),
    "romance": dict(name="Романтический сюрприз", days=30, price=199, tokens=1500, quests=1),
}
DAY = 86400


def now():
    return int(utc_now().timestamp())


def wish_id(item):
    return hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()[:24]


def rights(workspace):
    account = workspace.get("membership", {})
    current = now()
    plan = PLANS.get(account.get("plan")) if account.get("until", 0) > current else None
    legacy = bool(workspace.get("extended"))
    specials = [k for k, end in account.get("specials", {}).items() if end > current]
    return dict(extended=bool(plan or legacy), legacy=legacy,
                santa=max(50 if legacy else 4, plan["santa"] if plan else 4, 30 if "winter" in specials else 4),
                people=plan["people"] if plan else 0, reveal=bool(plan or "birthday" in specials))


def membership_view(workspace):
    account = deepcopy(workspace.get("membership", {}))
    reservations = account.pop("reservations", {})
    benefits = rights(workspace)
    account.update(benefits)
    account["reserved"] = len(reservations)
    account["shown"] = [key for key, entry in reservations.items()
                        if not entry["secret"] and (entry.get("shown") or benefits["reveal"])]
    account["hidden"] = sum(not entry["secret"] and key not in account["shown"]
                            for key, entry in reservations.items())
    account["keys"] = [wish_id(item) for item in workspace.get("wish", [])]
    return account


def record(workspace, label, amount=0, rubles=0):
    account = workspace.setdefault("membership", {})
    workspace["tokens"] += amount
    log = account.setdefault("log", [])
    log.insert(0, dict(label=label, amount=amount, rubles=rubles, at=now(), balance=workspace["tokens"]))
    del log[200:]


def apply_action(workspace, action, data):
    account = workspace.setdefault("membership", {})
    current = now()
    key = data.get("key")
    if not isinstance(key, str):
        raise ValueError("Выберите вариант.")
    if action == "tokens":
        count = data.get("count")
        if type(count) is not int or count not in PACKS:
            raise ValueError("Выберите пакет.")
        record(workspace, "Пополнение", count, PACKS[count])
    elif action == "plan" and key in PLANS:
        plan = PLANS[key]
        old = account.get("plan")
        remaining = max(0, account.get("until", 0) - current)
        if remaining and PLANS[old]["price"] > plan["price"]:
            raise ValueError("Менее дорогой тариф можно выбрать после окончания текущего.")
        account.update(plan=key, until=current + remaining + plan["days"] * DAY)
        account["quests"] = account.get("quests", 0) + plan["quests"]
        record(workspace, plan["name"], plan["tokens"], plan["price"])
    elif action == "renew" and key in PLANS and account.get("plan") == key:
        account["until"] = max(current, account["until"]) + 30 * DAY
        record(workspace, "Продление · " + PLANS[key]["name"], 0, PLANS[key]["renew"])
    elif action == "special" and key in SPECIALS:
        special = SPECIALS[key]
        dates = account.setdefault("specials", {})
        dates[key] = max(current, dates.get(key, 0)) + special["days"] * DAY
        account["quests"] = account.get("quests", 0) + special["quests"]
        record(workspace, special["name"], special["tokens"], special["price"])
    elif action == "quest" and key in ("clock", "island", "moon"):
        cost = {"clock": 100, "island": 200, "moon": 300}[key]
        if account.get("quests", 0):
            account["quests"] -= 1
            cost = 0
        record(workspace, "Расширенный квест" if cost else "Квест в подарок", -cost)
    elif action == "memory":
        people = account.setdefault("contacts", [])
        limit = rights(workspace)["people"]
        if key == "add":
            name, notes = data.get("name"), data.get("notes")
            if not (isinstance(name, str) and 0 < len(name.strip()) <= 60
                    and isinstance(notes, str) and 0 < len(notes.strip()) <= 400):
                raise ValueError("Укажите имя и предпочтения.")
            if limit is not None and len(people) >= limit:
                raise ValueError("Достигнут лимит профилей на вашем тарифе.")
            people.append(dict(id=token_urlsafe(12), name=name, notes=notes))
        else:
            account["contacts"] = [p for p in people if p["id"] != key]
    elif action == "share" and workspace["wish"]:
        account.setdefault("share", token_urlsafe(24))
    elif action == "unshare":
        account.pop("share", None)
        account.pop("reservations", None)
    elif action == "peek" and key in ("one", "all"):
        available = [entry for entry in account.get("reservations", {}).values()
                     if not entry["secret"] and not entry.get("shown")]
        if not available or rights(workspace)["reveal"]:
            raise ValueError("Нет скрытых бронирований для открытия.")
        for entry in ([choice(available)] if key == "one" else available):
            entry["shown"] = True
        record(workspace, "Открытие бронирований", -200 if key == "one" else -500)
    else:
        raise ValueError("Вариант недоступен.")
    if workspace["tokens"] < 0:
        raise ValueError("Недостаточно токенов. Пополните баланс.")
