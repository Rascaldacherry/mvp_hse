import json
from datetime import date

import pytest
import sqlalchemy as sa

from gifty.analytics import EventType
from gifty.assistant.model import ModelError
from gifty.assistant.tools import MAX_ATTEMPTS, QUESTIONS
from gifty.models import (
    AIConversation, AIMessage, AnalyticsEvent, GiftRequest, Interest, Recipient, RecipientInterest,
    RecipientPreference, User, UserSettings,
)
from gifty.product_search.contracts import ProductResult, ProviderError
from gifty.product_search.service import ProductSearchService


CHAT = "/api/v1/assistant/chat"
SESSION = "/api/v1/assistant/session"
FEEDBACK = "/api/v1/assistant/feedback"
SEARCH = {
    "queries": ["акварель", "набор красок"], "marketplaces": ["wb", "ozon"],
    "budget_min": 10000, "budget_max": 200000, "characteristics": ["акварель"],
}
REASON = "Сестра сможет брать любимые краски с собой на пленэр."


def call(name, **args):
    return {"id": "test-call", "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}


def selection(**fields):
    return call("select_products", items=[{"id": "p1", "reason": REASON, **fields}])


class Provider:
    def __init__(self):
        self.items = []
        self.calls = []

    def search(self, query, limit):
        self.calls.append((query, limit))
        if isinstance(self.items, Exception):
            raise self.items
        return self.items[:limit]


def product(external_id="1", title="Акварель", price=200000, **kwargs):
    return ProductResult("wb", external_id, title,
                         f"https://www.wildberries.ru/catalog/{external_id}/detail.aspx", price, **kwargs)


@pytest.fixture
def assistant(migrated_db, database_app, monkeypatch):
    app = database_app
    app.extensions["product_search"] = ProductSearchService({"wb": Provider(), "ozon": Provider()})
    app.config["PRODUCT_SEARCH_LIMIT"] = 6
    replies, requests = [], []

    def complete(payload):
        requests.append(payload)
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        if "choices" in reply:
            return reply
        return {"choices": [{"message": {"tool_calls": [reply]}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(app.extensions["assistant_model"], "complete", complete)
    return app.test_client(), app.extensions["product_search"].providers, replies, requests


def test_room_chat_uses_standalone_form_without_duplicate_header(assistant):
    client, *_ = assistant
    room = client.get("/").text
    assert 'id="chat-tab" role="tab" aria-selected="true"' in room
    assert 'id="quick-tab"' in room
    standalone = client.get("/assistant").text
    embedded = client.get("/assistant?embedded=1").text
    assert 'id="restart"' in standalone and 'id="restart"' not in embedded
    for page in (standalone, embedded):
        assert 'id="chat"' in page and 'id="login"' in page
        assert "Wildberries" in page and "Ozon" in page and "Яндекс Маркет" not in page


def test_guest_clarification_real_contract_and_grounding(assistant, migrated_db, database_app):
    client, providers, replies, requests = assistant
    assert client.get("/assistant").status_code == 200
    replies.append(call("ask_question", topic="interests"))
    first = client.post(CHAT, json={"message": "Сестре на день рождения"}).json
    assert first["message"] == QUESTIONS["interests"] and first["status"] == "clarification"
    assert first["search_attempts"] == 0 and not providers["wb"].calls
    body = {"conversation_id": first["conversation_id"], "message": "Рисует акварелью, бюджет от 100 до 2000 ₽"}
    assert database_app.test_client().post(CHAT, json=body).status_code == 404
    assert len(requests) == 1

    source = product(rating=4.8, reviews_count=51, price_condition="wb_wallet")
    providers["wb"].items = [source, product("2", price=200001), product("3", title="Карандаши"),
                             product("4", price=9999), product("5", currency="USD")]
    providers["ozon"].items = ProviderError("access_denied")
    replies.extend([call("search_products", **SEARCH), selection()])
    answer = client.post(CHAT, json=body)
    assert answer.status_code == 200
    assert answer.json["recommendations"] == [{"product": source.to_dict(), "reason": REASON}]
    assert answer.json["failed_marketplaces"] == ["ozon"]
    assert answer.json["conversation_id"] == first["conversation_id"]
    assert sorted(providers["wb"].calls) == sorted((query, 6) for query in SEARCH["queries"])
    assert [entry["role"] for entry in requests[1]["messages"]] == ["system", "user", "assistant", "user"]
    question = requests[1]["tools"][0]["function"]
    assert "interests" not in question["parameters"]["properties"]["topic"]["enum"]
    messages = requests[2]["messages"]
    assert messages[-2]["tool_calls"][0]["function"]["name"] == "search_products"
    assert messages[-1]["tool_call_id"] == "test-call" and messages[-1]["role"] == "tool"
    output = json.loads(messages[-1]["content"])
    assert output["status"] == "partial" and list(output["products"]) == ["p1"]
    assert output["products"]["p1"]["rating"] == 4.8
    assert output["results"][0]["marketplaces"]["ozon"]["status"] == "error"
    saved = migrated_db.session.get(AIConversation, first["conversation_id"])
    assert len(saved.messages) == 4 and REASON in saved.messages[-1].content


@pytest.mark.parametrize(("message", "model_limit", "cheapest_allowed"), [
    ("что подарить папе на новый год бюджет 5000", 500000, 250000),
    ("Подбери до 5 000 ₽", 5000, 250000),
    ("Бюджет 3000–5000 рублей", 2_000_000, 480000),
    ("Бюджет от 3000 до 5000 ₽", 2_000_000, 480000),
    ("Бюджет 5 тыс. рублей", None, 250000),
])
def test_chat_enforces_user_budget(assistant, message, model_limit, cheapest_allowed):
    client, providers, replies, requests = assistant
    cheap = product("2", price=250000)
    affordable = product("3", price=480000)
    providers["wb"].items = [product("1", title="Мужской костюм", price=1907000), cheap, affordable]
    search = dict(SEARCH, budget_min=500000, budget_max=model_limit, characteristics=[])
    replies.extend([call("search_products", **search), selection()])

    answer = client.post(CHAT, json={"message": message})

    assert answer.status_code == 200
    assert answer.json["recommendations"][0]["product"]["price"] == cheapest_allowed
    assert "500000" in requests[0]["messages"][0]["content"]


def test_chat_searches_after_unknown_interests_with_latest_budget(assistant):
    client, providers, replies, requests = assistant
    expected = product("3", price=480000)
    providers["wb"].items = [product("1", price=1907000), product("2", price=500001), expected]
    replies.extend([call("ask_question", topic="style"), call("ask_question", topic="interests")])
    first = client.post(CHAT, json={"message": "Что подарить папе на Новый год, бюджет 7000?"}).json
    body = {"conversation_id": first["conversation_id"]}
    clarification = client.post(CHAT, json={**body, "message": "Очень дорого, это больше 5000."})
    assert clarification.json["message"] == QUESTIONS["interests"]
    search = dict(SEARCH, budget_min=None, budget_max=None, characteristics=[])
    replies.extend([
        {"choices": [{"message": {"content": "Какой возраст папы?"}, "finish_reason": "length"}]},
        {"choices": [{"message": {"content": json.dumps(search)}, "finish_reason": "stop"}]},
        {"choices": [{"message": {"content": "Вот подходящий подарок."}, "finish_reason": "stop"}]},
        {"choices": [{
            "message": {"content": json.dumps({"items": [{"id": "p1", "reason": REASON}]})},
            "finish_reason": "stop",
        }]},
    ])

    answer = client.post(CHAT, json={**body, "message": "Не знаю."})

    assert answer.status_code == 200
    assert answer.json["recommendations"][0]["product"] == expected.to_dict()
    assert answer.json["conversation_id"] == first["conversation_id"]
    assert [tool["function"]["name"] for tool in requests[2]["tools"]] == ["search_products"]
    assert requests[3]["response_format"]["json_schema"]["name"] == "search_products"
    assert requests[5]["response_format"]["json_schema"]["name"] == "select_products"


def test_chat_recovers_plain_text_after_successful_search(assistant):
    client, providers, replies, requests = assistant
    expected = product(price=480000)
    providers["wb"].items = [expected]
    search = dict(SEARCH, budget_min=500000, budget_max=500000)
    replies.extend([
        call("search_products", **search),
        {"choices": [{"message": {"content": "Вот подходящий подарок."}, "finish_reason": "stop"}]},
        {"choices": [{
            "message": {"content": json.dumps({"items": [{"id": "p1", "reason": REASON}]})},
            "finish_reason": "stop",
        }]},
    ])

    answer = client.post(CHAT, json={"message": "Папе на день рождения, бюджет 5000"})

    assert answer.status_code == 200 and answer.json["status"] == "recommendations"
    assert answer.json["recommendations"][0]["product"] == expected.to_dict()
    assert requests[2]["response_format"]["json_schema"]["name"] == "select_products"


def test_chat_records_start_and_first_recommendations_for_hypothesis(assistant, migrated_db):
    client, providers, replies, _ = assistant
    providers["wb"].items = [product()]
    replies.append(call("ask_question", topic="interests"))
    first = client.post(CHAT, json={"message": "Что подарить папе на Новый год, бюджет 5000?"}).json
    assert first["status"] == "clarification"
    lookup = sa.select(AnalyticsEvent).order_by(AnalyticsEvent.id)
    started = migrated_db.session.scalars(lookup).one()
    assert started.event_type == EventType.GIFT_SEARCH_STARTED
    assert started.properties == {"source": "assistant", "budget_max_kopecks": 500000}

    replies.extend([call("search_products", **SEARCH), selection(),
                    call("search_products", **SEARCH), selection()])
    for message in ["не знаю", "поищи ещё"]:
        response = client.post(CHAT, json={"conversation_id": first["conversation_id"], "message": message})
        assert response.json["status"] == "recommendations"

    started, generated = migrated_db.session.scalars(lookup).all()
    assert generated.event_type == EventType.IDEAS_GENERATED
    assert generated.gift_request_id == started.gift_request_id
    assert generated.session_id == started.session_id
    assert generated.entity_type == started.entity_type == "ai_conversation"
    assert generated.entity_id == started.entity_id == first["conversation_id"]
    assert generated.occurred_at >= started.occurred_at
    assert generated.properties == {"source": "assistant", "budget_max_kopecks": 500000,
                                    "interests_unknown": True, "recommendation_count": 1}
    gift_request = migrated_db.session.get(GiftRequest, generated.gift_request_id)
    assert gift_request.conversation_id == first["conversation_id"]
    assert gift_request.guest_session_id == generated.session_id
    assert gift_request.status == "completed"
    assert gift_request.prompt is None


def test_guest_can_rate_first_recommendations_once(assistant, migrated_db, database_app):
    client, providers, replies, _ = assistant
    providers["wb"].items = [product()]
    replies.append(call("ask_question", topic="interests"))
    first = client.post(CHAT, json={"message": "Сестре на день рождения"}).json
    payload = {"conversation_id": first["conversation_id"], "rating": 4}
    assert not first.get("feedback_available")
    assert client.post(FEEDBACK, json=payload).status_code == 409
    for invalid in [0, 6, True, "4"]:
        assert client.post(FEEDBACK, json={**payload, "rating": invalid}).status_code == 400
    replies.append(call("ask_question", topic="occasion"))
    other_guest = database_app.test_client()
    assert other_guest.post(CHAT, json={"message": "Подарок коллеге"}).status_code == 200
    assert other_guest.post(FEEDBACK, json=payload).status_code == 404

    replies.extend([call("search_products", **SEARCH), selection(),
                    call("search_products", **SEARCH), selection()])
    followup = {"conversation_id": first["conversation_id"], "message": "Рисует акварелью, до 2000 ₽"}
    answer = client.post(CHAT, json=followup).json
    assert answer["feedback_available"] is True
    response = client.post(FEEDBACK, json=payload)
    assert response.status_code == 200 and response.json == {"rating": 4}
    assert client.post(FEEDBACK, json={**payload, "rating": 2}).json == {"rating": 4}
    assert not client.post(CHAT, json={**followup, "message": "Покажи ещё идеи"}).json.get("feedback_available")

    event = migrated_db.session.scalars(sa.select(AnalyticsEvent).where(
        AnalyticsEvent.event_type == EventType.FEEDBACK_SUBMITTED,
    )).one()
    assert event.entity_type == "ai_conversation" and event.entity_id == first["conversation_id"]
    assert event.properties == {"source": "assistant", "rating": 4, "scale": 5}
    gift_request = migrated_db.session.get(GiftRequest, event.gift_request_id)
    assert gift_request.guest_session_id == event.session_id


@pytest.mark.parametrize("bad_pick", [
    {"id": "wb:404"}, {"price": 7}, {"reason": "Цена 7 ₽"}, {"reason": "В наличии"},
    {"reason": "https://example.test"}, {"rating": 5}, {"url": "https://example.test"},
])
def test_untrusted_fields_never_reach_client(assistant, bad_pick):
    client, providers, replies, requests = assistant
    providers["wb"].items = [product()]
    replies.extend([call("search_products", **SEARCH), selection(**bad_pick), selection()])
    answer = client.post(CHAT, json={"message": "Сестре"})
    assert answer.json["recommendations"] == [{"product": product().to_dict(), "reason": REASON}]
    assert len(requests) == 3 and "error" in json.loads(requests[-1]["messages"][-1]["content"])


def test_empty_retry_changes_terms_and_cannot_raise_budget(assistant):
    client, providers, replies, requests = assistant
    providers["wb"].items = [product(price=200001)]
    for phrase, maximum in [("краски", 200000), (" КРАСКИ ", 200000), ("набор", 900000),
                            ("акварель", 200000), ("палитра", 200000)]:
        replies.append(call("search_products", **dict(SEARCH, queries=[phrase], budget_max=maximum)))
    result = client.post(CHAT, json={"message": "Для художницы"}).json
    assert result["status"] == "empty" and result["recommendations"] == []
    assert result["search_attempts"] == MAX_ATTEMPTS
    assert [q for q, _ in providers["wb"].calls] == ["краски", "акварель", "палитра"]
    assert [tool["function"]["name"] for tool in requests[1]["tools"]] == ["search_products"]


def test_retry_when_model_rejects_products(assistant):
    client, providers, replies, requests = assistant
    def candidates(query, limit):
        if query == "акварель для пленэра":
            return [product(), product("2", "Акварель для пленэра")]
        return [product()]

    providers["wb"].search = candidates
    replies.extend([call("search_products", **SEARCH), call("select_products", items=[]),
                    call("search_products", **dict(SEARCH, queries=["акварель для пленэра"])), selection(id="p2")])
    result = client.post(CHAT, json={"message": "Для художницы"}).json
    assert result["status"] == "recommendations" and result["search_attempts"] == 2
    assert result["recommendations"][0]["product"]["external_id"] == "2"
    assert list(json.loads(requests[-1]["messages"][-1]["content"])["products"]) == ["p2"]


def test_total_outage_does_not_add_dialog_or_retry(assistant, migrated_db):
    client, providers, replies, requests = assistant
    for provider in providers.values():
        provider.items = ProviderError("timeout")
    replies.append(call("search_products", **SEARCH))
    answer = client.post(CHAT, json={"message": "Хочу подарок"})
    assert answer.status_code == 502 and answer.json["status"] == "error"
    assert answer.json["search_attempts"] == 1 and not answer.json["recommendations"]
    assert not migrated_db.session.scalar(sa.select(AIConversation))


def test_profile_requires_ownership_and_personalization(assistant, migrated_db):
    client, providers, replies, requests = assistant
    db = migrated_db
    user = User(username="owner", email="owner@example.test", settings=UserSettings())
    user.set_password("test-password")
    other = User(username="other", email="other@example.test", password_hash=user.password_hash)
    recipient = Recipient(user=user, name="TestName", birth_date=date(2000, 5, 1),
                          preferred_budget_max=200000, notes="PRIVATE_NOTES", city="PRIVATE_CITY")
    recipient.interests.append(RecipientInterest(interest=Interest(name="Живопись", category="Искусство")))
    recipient.preferences.append(RecipientPreference(preference_type="color", value="синий", is_positive=False))
    foreign = Recipient(user=other, name="ForeignName")
    db.session.add_all([recipient, foreign])
    db.session.commit()
    user_id, recipient_id, foreign_id = user.id, recipient.id, foreign.id
    body = {"message": "Что подарить?", "recipient_id": recipient_id}
    assert client.post(CHAT, json=body).status_code == 404
    assert client.post(SESSION, json={"username": "owner", "password": "no"}).status_code == 401
    assert client.post(SESSION, json={"username": "owner", "password": "test-password"}).status_code == 200
    assert client.post(CHAT, json=body).status_code == 404
    db.session.get(User, user_id).settings.ai_personalization_enabled = True
    db.session.commit()
    assert client.post(CHAT, json=dict(body, recipient_id=foreign_id)).status_code == 404
    assert not requests
    page = client.get("/assistant").text
    assert "TestName" in page and "ForeignName" not in page
    replies.extend([call("ask_question", topic="occasion"), call("ask_question", topic="style")])
    first = client.post(CHAT, json=body)
    assert first.status_code == 200
    continuation = {"message": "Юбилей", "conversation_id": first.json["conversation_id"]}
    assert client.post(CHAT, json=continuation).status_code == 200
    for request in requests:
        profile = request["messages"][1]["content"]
        assert "Живопись" in profile and "синий" in profile and "200000" in profile
        assert "PRIVATE" not in profile and "TestName" not in profile and "2000-05" not in profile
        topics = request["tools"][0]["function"]["parameters"]["properties"]["topic"]["enum"]
        assert not {"age", "budget", "interests"}.intersection(topics)
    assert client.delete(SESSION, json={}).status_code == 200
    assert client.post(CHAT, json=continuation).status_code == 404


def test_validation_and_untrusted_model_output(assistant, migrated_db):
    client, providers, replies, requests = assistant
    for payload in [{}, {"message": " "}, {"message": "x", "user_id": 1},
                    {"message": "x", "conversation_id": True}, {"message": "x" * 4001}]:
        assert client.post(CHAT, json=payload).status_code == 400
    assert not requests
    replies.extend([call("invent_products"), call("ask_question", topic="UNKNOWN"), ModelError("model_unavailable")])
    for status in [502, 502, 503]:
        assert client.post(CHAT, json={"message": "Привет"}).status_code == status
    assert not migrated_db.session.scalar(sa.select(AIMessage))
    assert not providers["wb"].calls


def test_room_identity_is_used_for_chat_and_expires_on_logout(assistant, migrated_db):
    client, _, replies, _ = assistant
    headers = {"X-Gifty": "1"}
    fields = dict(email="room@example.test", password="test-password", name="Аня",
                  age="28", gender="woman", city="Москва", role="user")
    profile = client.post("/api/register", headers=headers, json=fields).json["profile"]
    for url in ("/assistant", "/assistant?embedded=1"):
        page = client.get(url).text
        assert "<h1>Кого сегодня <em>порадуем?</em></h1>" in page
        footer = page.split('class="profile-strip"')[1]
        assert "<em>Аня</em>" in footer and "я рад тебя видеть!" in footer
        assert 'id="token-count">5000</span>' in footer
        assert 'id="login"' not in page and 'id="logout"' not in page
    assert client.delete(SESSION, json={}).status_code == 409
    assert client.post(SESSION, json={}).status_code == 409
    replies.append(call("ask_question", topic="interests"))
    first = client.post(CHAT, json={"message": "Сестре на день рождения"}).json
    cid = first["conversation_id"]
    assert migrated_db.session.get(AIConversation, cid).user_id == profile["id"]
    with client.session_transaction() as browser:
        assert "assistant" not in browser
    client.post("/api/logout", headers=headers, json={})
    assert 'id="login"' in client.get("/assistant?embedded=1").text
    assert client.post(CHAT, json={"conversation_id": cid, "message": "Рисование"}).status_code == 404
    credentials = {"email": fields["email"], "password": fields["password"]}
    assert client.post("/api/login", headers=headers, json=credentials).status_code == 200
    assert "<em>Аня</em>" in client.get("/assistant").text


def test_extended_set_advice(assistant, migrated_db):
    client, _, replies, requests = assistant
    url = "/api/v1/assistant/compare"
    data = {"options": ["Чай и свеча", "Кофе и кружка"], "wishes": "Мама любит чай"}
    assert client.post(url, json=data).status_code == 403
    headers = {"X-Gifty": "1"}
    profile = client.post("/api/register", headers=headers, json=dict(
        email="sets@example.test", password="test-password", name="Аня",
        age="28", gender="woman", city="Москва", role="user")).json["profile"]
    assert client.post(url, json=data).status_code == 403
    client.post("/api/demo/plan", headers=headers, json=dict(owner=profile["id"], key="detail", version=0))
    assert client.post(url, json=data | {"options": ["x"] * 4}).status_code == 400
    assert not requests
    result = dict(choice=1, reason="Любит чай", card="Тёплых вечеров!")
    replies.extend([call("choose_set", **result), call("choose_set", **(result | {"choice": 3})),
                    ModelError("model_unavailable")])
    answer = client.post(url, json=data).json
    assert answer["balance"] == 5900 and all(answer[k] == v for k, v in result.items())
    assert client.post(url, json=data).status_code == 502
    assert client.post(url, json=data).status_code == 503
    client.post("/api/logout", json={}, headers=headers)
    assert client.post(url, json=data).status_code == 403


def test_studio_debits_only_on_success(assistant, migrated_db):
    client, _, replies, _ = assistant
    url = "/api/v1/assistant/create"
    data = {"kind": "greeting", "text": "Для друга"}
    assert client.post(url, json=data).status_code == 403
    client.post("/api/register", headers={"X-Gifty": "1"}, json=dict(
        email="creative@example.test", password="test-password", name="Аня",
        age="28", gender="woman", city="Москва", role="user"))
    assert client.post(url, json=data | {"kind": "concierge"}).status_code == 403
    replies.extend([ModelError("model_unavailable"), call("create_present", text="С праздником!")])
    assert client.post(url, json=data).status_code == 503
    assert client.post(url, json=data).json["balance"] == 4950
    assert client.get("/api/session").json["profile"]["workspace"]["tokens"] == 4950
