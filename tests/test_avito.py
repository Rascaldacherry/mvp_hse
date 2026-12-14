import json
from urllib.parse import parse_qs, urlsplit

import pytest

from gifty import create_app
from gifty.product_search.contracts import ProductResult, ProviderError
from gifty.product_search.ranking import expand_query


SEARCH = "/api/v1/products/search"
PREVIEW = "/api/v1/products/avito/preview"
SUGGEST = "/api/v1/gifts/queries"
PHRASES = ["Кожаный кошелек", "Керамическая кружка", "Ароматическая свеча",
           "Браслет ручной работы", "Деревянная шкатулка"]


@pytest.fixture
def app(instance_dir):
    return create_app({
        "SQLALCHEMY_DATABASE_URI": "sqlite://", "APP_ENV": "development", "TESTING": True,
        "AVITO_ACCESS_TOKEN": "", "AVITO_FEED_PATH": "", "PRODUCT_SEARCH_LIMIT": 4,
    }, instance_path=str(instance_dir))


def listing(number, title, **extras):
    return dict({"id": number, "title": title, "price": 1200, "status": "active",
                 "address": "Москва, улица Примерная 1", "url": f"https://www.avito.ru/moskva/podarok_{number}"},
                **extras)


def set_feed(app, path, rows):
    path.write_text(json.dumps({"resources": rows}), encoding="utf-8")
    app.extensions["product_search"].providers["avito"].feed = path


def search(app, queries=None, **options):
    payload = {"queries": queries or ["кошелек"], "marketplaces": ["avito"], **options}
    return app.test_client().post(SEARCH, json=payload)


def first(response):
    return response.json["results"][0]["marketplaces"]["avito"]


@pytest.mark.parametrize("phrase", PHRASES)
def test_keyword_handoff_filters_and_seller_cards(app, tmp_path, phrase):
    app.config["GIFT_QUERY_MODE"] = "keywords"
    set_feed(app, tmp_path / "feed.json", [
        listing(10, phrase.replace("е", "ё"), image_url="https://10.img.avito.st/image/test",
                seller_name="Мастерская", seller_rating=4.8, condition="new", is_handmade=True),
        listing(11, phrase, city="Казань"), listing(12, phrase, price=499),
        listing(13, phrase, price=1201), listing(14, phrase, status="removed"),
        listing(15, "Куплю " + phrase), listing(16, "Ремонт " + phrase), listing(17, "Аренда " + phrase),
        listing(18, phrase, finish_time="2000-01-01T10:00:00Z"),
        listing(19, "Букет роз"), listing(10, phrase), listing(20, phrase, price=500),
    ])
    client = app.test_client()
    result = client.post(SUGGEST, json={"prompt": "Понравится " + phrase, "city": "Москва",
                                        "budget_min": 500, "budget_max": 1200})
    assert result.json["source"] == "keywords"
    data = result.json["search"]
    assert data["queries"] == [phrase.lower()]
    assert "prompt" not in data
    result = first(search(app, **data))
    assert result["count"] == 2 and result["status"] == "ok"
    best, other = result["products"]
    assert best["price"] == 120000 and other["price"] == 50000
    assert best["city"] == "Москва" and "Примерная" not in str(best)
    assert best["seller_rating"] == 4.8 and best["is_handmade"] is True
    assert best["image_url"] and best["seller_name"] == "Мастерская"
    assert 0 < other["relevance_score"] < best["relevance_score"] <= 100
    assert other["is_handmade"] is None and other["is_personalizable"] is None
    assert other["condition"] is None and other["seller_rating"] is None


def test_links_without_catalog_and_expansion(app):
    response = search(app, PHRASES, city="Москва", budget_min=100, budget_max=2500)
    assert response.status_code == 502
    for row in response.json["results"]:
        avito = row["marketplaces"]["avito"]
        assert avito["products"] == [] and avito["error"]["code"] == "avito_not_configured"
        links = avito["search_links"]
        assert 1 < len(links) <= 3
        parsed = urlsplit(links[0]["url"])
        assert parsed.netloc == "www.avito.ru" and parsed.path == "/moskva"
        assert parse_qs(parsed.query) == {"q": [row["query"]], "pmin": ["100"], "pmax": ["2500"]}
    assert expand_query("iPhone 18") == ["iPhone 18"]
    assert expand_query("свеча зажигания") == ["свеча зажигания"]
    url = first(search(app, ["чай & кофе"], city="Тула"))["search_links"][0]["url"]
    assert parse_qs(urlsplit(url).query)["q"] == ["чай & кофе Тула"]


def test_saved_search_needs_no_profile_and_is_request_scoped(app, monkeypatch):
    client = app.test_client()
    def forbidden(*args):
        pytest.fail("A preview must not contact a marketplace")

    monkeypatch.setattr(app.extensions["product_search"].providers["avito"].transport, "get", forbidden)
    items = [listing(n, "Кружка керамическая", seller_name="private", seller_rating=5,
                     phone="private", url=f"/moskva/podarok_{n}?tracking=private",
                     image_url="https://10.img.avito.st/image/test") for n in range(1, 7)]
    items += [items[0], listing(7, "Кружка керамическая", price=5001),
              listing(8, "Кружка керамическая", url="/kazan/podarok_8"),
              listing(9, "Кружка керамическая", url="https://evil.example/9")]
    params = {"queries": ["керамическая кружка"], "city": "Москва", "budget_max": 5000}
    response = client.post(PREVIEW, json={"items": items, "search": params})
    assert response.status_code == 200 and "private" not in response.text
    result = first(response)
    assert result["count"] == 4 and result["search_links"]
    product = result["products"][0]
    assert product["price"] == 120000 and product["city"] == "Москва"
    assert product["url"] == "https://www.avito.ru/moskva/podarok_1"
    assert product["image_url"] == "https://10.img.avito.st/image/test"
    assert product["seller_name"] is product["seller_rating"] is None
    params["limit"] = 20
    assert first(client.post(PREVIEW, json={"items": items, "search": params}))["count"] == 6
    assert first(search(app))["error"]["code"] == "avito_not_configured"
    assert client.post(PREVIEW, json={"items": [items[-1]], "search": params}).status_code == 422
    assert client.post(PREVIEW, json={"items": items * 20, "search": params}).status_code == 400
    assert client.post(PREVIEW, data=b"x"*300000, content_type="application/json").status_code == 413


@pytest.mark.parametrize("path", [PREVIEW, "/api/v1/products/ozon/preview", SUGGEST])
def test_prototype_endpoints_development_only(instance_dir, path):
    app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite://", "APP_ENV": "production",
                      "WB_MODE": "direct"}, instance_path=str(instance_dir))
    assert app.test_client().post(path, json={}).status_code == 404


def test_room_and_prototype_share_assets_with_the_chat_available(app):
    client = app.test_client()
    for prefix in ("", "/prototype"):
        assert 'src="offers.js"' in client.get(prefix + "/").text
        for path in ("/offers.js", "/commerce.js", "/fonts/files/nunito-cyrillic-wght-normal.woff2"):
            assert client.get(prefix + path).status_code == 200
    page = client.get("/assistant")
    assert page.status_code == 200
    assert all(name in page.text for name in ("Авито", "Ozon", "Wildberries"))


def test_authorized_api_once_per_batch_limits_and_no_profile(app, monkeypatch):
    provider = app.extensions["product_search"].providers["avito"]
    provider.token = "test-token"
    calls = []

    def get(url, params, headers):
        calls.append(url)
        assert url == "https://api.avito.ru/core/v1/items"
        assert params == {"page": 1, "per_page": 99, "status": "active"}
        assert headers == {"Authorization": "Bearer test-token"}
        return {"resources": [listing(i, "Кожаный кошелёк", phone="not-public") for i in range(10)]}

    monkeypatch.setattr(provider.transport, "get", get)
    response = search(app, ["кошелек", "кожаный кошелек"], city="Москва")
    assert len(calls) == 1 and response.json["status"] == "ok"
    assert "test-token" not in response.text and "not-public" not in response.text
    rows = [r["marketplaces"]["avito"] for r in response.json["results"]]
    assert [r["count"] for r in rows] == [4, 4]
    assert len({p["external_id"] for r in rows for p in r["products"]}) == 8
    assert first(search(app, limit=1))["count"] == 1

    def denied(*args):
        raise ProviderError("rate_limited")

    monkeypatch.setattr(provider.transport, "get", denied)
    assert first(search(app))["error"]["code"] == "rate_limited"


def test_invalid_and_empty_are_separate(app, tmp_path):
    path = tmp_path / "feed.json"
    url = "https://10.img.avito.st/image/test"
    set_feed(app, path, [listing(1, "Кошелек", images=[{}, {"url": url}])])
    assert first(search(app))["products"][0]["image_url"] == url
    set_feed(app, path, [listing(1, "Кошелек", url="https://www.avito.ru@other.test/1")])
    assert first(search(app))["error"]["code"] == "invalid_response"
    set_feed(app, path, [listing(1, "Кошелек", image_url="https://avito.st.example.com/a",
                                 is_handmade="yes", seller_rating=True)])
    item = first(search(app))["products"][0]
    assert item["image_url"] is item["is_handmade"] is item["seller_rating"] is None
    assert first(search(app, city="Самара"))["status"] == "empty"
    set_feed(app, path, [])
    assert first(search(app))["status"] == "empty"
    path.write_text("{", encoding="utf-8")
    assert first(search(app))["error"]["code"] == "invalid_response"


@pytest.mark.parametrize("bad", [
    {"budget_min": -1}, {"budget_max": True}, {"budget_min": 101, "budget_max": 100},
    {"budget_max": 1.1}, {"city": []}, {"city": " "}, {"city": "A&url=x"}, {"city": "я"*81},
])
def test_bad_filters(app, bad):
    assert search(app, **bad).status_code == 400
    assert app.test_client().post(SUGGEST, json={"prompt": "чай", **bad}).status_code == 400


def test_ml_callback_and_partial_results(app):
    client = app.test_client()
    assert client.get("/prototype/").status_code == 200
    assert client.get("/prototype/offers.js").status_code == 200
    profile = {"age": 31, "recipient": "Другу", "interest": "Хобби", "city": "Казань",
               "budget_max": 1500, "idea_limit": 5}

    def model(data):
        assert data == profile
        return {"queries": PHRASES, "budget_min": 500, "budget_max": 3000, "city": "Москва",
                "notes": "private", "limit": 1}

    app.config["GIFT_QUERY_MODEL"] = model
    reply = client.post(SUGGEST, json=profile).json
    assert reply == {"source": "ml", "search": {"queries": PHRASES, "city": "Казань", "limit": 1,
                                               "budget_min": 500, "budget_max": 1500}}

    class Shop:
        def search(self, query, limit):
            return [ProductResult("wb", str(i), query, "https://example.test", i)
                    for i in [200, 150000, 150001]]

    providers = app.extensions["product_search"].providers
    providers["wb"] = providers["ozon"] = Shop()
    result = client.post(SEARCH, json=reply["search"])
    assert result.status_code == 200 and result.json["status"] == "partial"
    for row in result.json["results"]:
        shops = row["marketplaces"]
        assert shops["avito"]["status"] == "error"
        assert shops["wb"]["products"][0]["price"] == 150000
        assert shops["ozon"]["count"] == 1
    app.config["GIFT_QUERY_MODEL"] = lambda data: {"queries": []}
    assert client.post(SUGGEST, json=profile).status_code == 502
    assert client.post(SUGGEST, json={"prompt": "чай", "url": "private"}).status_code == 400


def test_three_shops_three_phrases_and_model_limit(app, tmp_path):
    phrases = PHRASES[:3]
    app.config["GIFT_QUERY_MODEL"] = lambda profile: {"queries": phrases, "city": "Москва"}
    set_feed(app, tmp_path / "feed.json", [
        listing(100 * i + j, phrase) for i, phrase in enumerate(phrases) for j in range(1, 7)
    ])

    class Store:
        def __init__(self, name):
            self.name = name

        def search(self, query, limit):
            return [ProductResult(self.name, str(j), query, "https://example.test", 100000)
                    for j in range(limit)]

    providers = app.extensions["product_search"].providers
    for shop in ("wb", "ozon"):
        providers[shop] = Store(shop)
    client = app.test_client()
    payload = client.post(SUGGEST, json={"prompt": "Идеи для друга"}).json["search"]
    response = client.post(SEARCH, json=payload).json
    assert response["status"] == "ok" and len(response["results"]) == 3
    for row in response["results"]:
        assert set(row["marketplaces"]) == {"wb", "ozon", "avito"}
        assert all(len(entry["products"]) == 4 for entry in row["marketplaces"].values())


def test_rank_material_and_explicit_attributes(app, tmp_path):
    set_feed(app, tmp_path / "feed.json", [
        listing(1, "Кошелёк из кожи"), listing(2, "Кошелёк из кожи", is_personalizable=True),
        listing(3, "Браслет", is_handmade=True),
        listing(4, "Браслет не ручной работы"), listing(5, "Кошелёк из ткани"),
    ])
    results = search(app, ["кожаный кошелек", "браслет ручной работы"]).json["results"]
    assert [[item["external_id"] for item in row["marketplaces"]["avito"]["products"]]
            for row in results] == [["2", "1"], ["3"]]


def test_default_stub_and_model_replacement(app, monkeypatch):
    monkeypatch.delenv("GIFT_QUERY_MODE", raising=False)
    client = app.test_client()
    profile = {"prompt": "Друг любит кофе и рисование", "city": "Москва", "budget_max": 5000}
    result = client.post(SUGGEST, json=profile).json
    assert result == {"source": "stub", "search": {
        "queries": ["керамическая кружка"], "city": "Москва", "budget_max": 5000, "limit": 4,
    }}
    app.config["GIFT_QUERY_MODEL"] = lambda data: ["книга", "книга", " блокнот "]
    reply = client.post(SUGGEST, json=profile).json
    assert reply["source"] == "ml" and reply["search"]["queries"] == ["книга", "блокнот"]


@pytest.mark.parametrize("profile", [
    {"prompt": "Любит керамику"}, {"interest": "Хобби"}, {"interest": "Геймеру"},
    {"interest": "ЗОЖ"}, {"interest": "Для души", "age": 1}, {"prompt": "Не знаю интересов"},
])
@pytest.mark.parametrize("count", [2, 5])
def test_stub_ignores_profile_and_idea_count(app, profile, count):
    app.config["GIFT_QUERY_MODE"] = "stub"
    reply = app.test_client().post(SUGGEST, json={**profile, "idea_limit": count}).json
    assert reply["source"] == "stub"
    assert reply["search"] == {"queries": ["керамическая кружка"], "limit": 4}


def test_related_mode_keeps_previous_suggestions(app):
    app.config["GIFT_QUERY_MODE"] = "related"
    reply = app.test_client().post(SUGGEST, json={"prompt": "Любит кофе", "idea_limit": 5}).json
    assert reply["source"] == "keywords"
    assert len(set(reply["search"]["queries"])) == 5
    assert reply["search"]["limit"] == 4
