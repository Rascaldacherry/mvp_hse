import json
from io import BytesIO
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

import pytest

from gifty import create_app
from gifty.product_search.contracts import ProductResult, ProviderError
from gifty.product_search.providers.common import rubles_to_minor
from gifty.product_search.providers.ozon import OzonProvider
from gifty.product_search.providers.wb import WildberriesProvider
from gifty.product_search.service import ProductSearchService
from gifty.product_search.transport import JsonTransport, NoRedirects


class StubProvider:
    def __init__(self, marketplace, error=None, count=30):
        self.marketplace, self.error, self.count = marketplace, error, count
        self.calls = []

    def search(self, query, limit):
        self.calls.append((query, limit))
        if self.error:
            raise self.error
        return [ProductResult(self.marketplace, str(i), query, "https://example.test/", 12345)
                for i in range(min(limit, self.count))]


class StubTransport:
    def __init__(self, payload):
        self.payload = payload
        self.calls = []

    def get(self, url, params, headers=None):
        self.calls.append((url, params, headers))
        return self.payload


@pytest.fixture
def search_app(instance_dir):
    app = create_app({
        "TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "PRODUCT_SEARCH_LIMIT": 4, "PRODUCT_SEARCH_TIMEOUT": 1,
    }, instance_path=str(instance_dir))
    providers = {name: StubProvider(name) for name in ("wb", "ozon")}
    app.extensions["product_search"] = ProductSearchService(providers)
    return app, providers


def test_batch_four_per_marketplace_without_database(search_app):
    app, providers = search_app
    response = app.test_client().post("/api/v1/products/search", json={
        "queries": ["iphone 18", "золотой браслет картье", "книга"],
    })
    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "ok" and body["limit_per_marketplace"] == 4
    assert [row["query"] for row in body["results"]] == ["iphone 18", "золотой браслет картье", "книга"]
    for row in body["results"]:
        for name in ("wb", "ozon"):
            result = row["marketplaces"][name]
            assert result["count"] == len(result["products"]) == 4
            assert result["checked_at"].endswith("+00:00")
            assert result["products"][0]["price"] == 12345
            assert result["products"][0]["currency"] == "RUB"
    assert all(len(provider.calls) == 3 for provider in providers.values())


def test_limit_selection_normalization_and_config(search_app):
    app, providers = search_app
    app.config["PRODUCT_SEARCH_LIMIT"] = 2
    client = app.test_client()
    response = client.post("/api/v1/products/search", json={"queries": [" книга  ", "книга"], "marketplaces": ["ozon"]})
    body = response.get_json()
    assert len(body["results"]) == 1
    assert body["results"][0]["marketplaces"]["ozon"]["count"] == 2
    assert providers["wb"].calls == []
    assert providers["ozon"].calls == [("книга", 2)]
    response = client.post("/api/v1/products/search", json={"queries": ["книга"], "limit": 7})
    assert all(row["count"] == 7 for row in response.get_json()["results"][0]["marketplaces"].values())


@pytest.mark.parametrize("payload", [
    None, [], {}, {"queries": "книга"}, {"queries": []}, {"queries": [" "]},
    {"queries": [1]}, {"queries": ["x" * 201]}, {"queries": ["x"] * 11},
    {"queries": ["x"], "limit": True}, {"queries": ["x"], "limit": 0},
    {"queries": ["x"], "limit": 21}, {"queries": ["x"], "limit": 4.5},
    {"queries": ["x"], "limit": "4"}, {"queries": ["x"], "marketplaces": []},
    {"queries": ["x"], "marketplaces": ["wb", "wb"]},
    {"queries": ["x"], "marketplaces": ["unknown"]},
    {"queries": ["x"], "marketplaces": [{}]}, {"queries": ["x"], "extra": True},
])
def test_invalid_input_never_calls_marketplaces(search_app, payload):
    app, providers = search_app
    response = app.test_client().post("/api/v1/products/search", data=json.dumps(payload), content_type="application/json")
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_request"
    assert not any(provider.calls for provider in providers.values())


def test_bad_json_media_type_and_body_limit(search_app):
    app, providers = search_app
    client = app.test_client()
    assert client.post("/api/v1/products/search", data="{}").status_code == 415
    assert client.post("/api/v1/products/search", data="{", content_type="application/json").status_code == 400
    assert client.post("/api/v1/products/search", json={"queries": ["x" * 17000]}).status_code == 413
    assert not any(provider.calls for provider in providers.values())


def test_wb_search_link_on_denial(search_app):
    app, providers = search_app
    providers["wb"].error = ProviderError("access_denied")
    query = "кружка & блюдце"
    response = app.test_client().post("/api/v1/products/search", json={"queries": [query], "marketplaces": ["wb"]})
    wb = response.json["results"][0]["marketplaces"]["wb"]
    assert response.status_code == 502 and wb["products"] == []
    url = urlsplit(wb["search_links"][0]["url"])
    assert url.hostname == "www.wildberries.ru" and parse_qs(url.query) == {"search": [query]}
    assert providers["wb"].calls == [(query, 4)]


def test_partial_empty_and_total_failure(search_app, caplog):
    app, providers = search_app
    client = app.test_client()
    providers["ozon"].error = ProviderError("access_denied")
    response = client.post("/api/v1/products/search", json={"queries": ["книга"]})
    assert response.status_code == 200 and response.json["status"] == "partial"
    result = response.json["results"][0]["marketplaces"]
    assert result["wb"]["count"] == 4
    assert result["ozon"]["error"]["code"] == "access_denied"
    providers["wb"].error = RuntimeError("DO_NOT_EXPOSE_COOKIE")
    response = client.post("/api/v1/products/search", json={"queries": ["книга"]})
    assert response.status_code == 502 and response.json["status"] == "error"
    assert "DO_NOT_EXPOSE_COOKIE" not in response.text + caplog.text
    for provider in providers.values():
        provider.error, provider.count = None, 0
    response = client.post("/api/v1/products/search", json={"queries": ["книга"]})
    assert response.status_code == 200 and response.json["status"] == "ok"
    assert all(row["status"] == "empty" for row in response.json["results"][0]["marketplaces"].values())


@pytest.mark.parametrize("nested", [True, False])
def test_wb_formats_deduplication_and_minor_units(nested):
    products = [
        {"id": 12, "name": "Книга", "sizes": [{"price": {"product": 123456, "basic": 150000}}]},
        {"id": 12, "name": "Повтор", "salePriceU": 100},
        {"id": 13, "name": "Другая книга", "salePriceU": 9900, "priceU": 12000},
        {"id": 14, "name": "Без цены"},
    ]
    payload = {"products": products}
    transport = StubTransport({"data": payload} if nested else payload)
    result = WildberriesProvider(transport).search("книга & чай", 4)
    assert [product.external_id for product in result] == ["12", "13"]
    assert [product.price for product in result] == [123456, 9900]
    assert result[0].original_price == 150000
    assert transport.calls[0][1]["query"] == "книга & чай"


@pytest.mark.parametrize("legacy,string_widget", [(False, False), (False, True), (True, True)])
def test_ozon_formats_exact_price_and_safe_url(legacy, string_widget):
    states = [{"textAtom": {"text": "Книга &amp; чай"}}, {"priceV2": {"price": [
        {"textStyle": "PRICE", "text": "1\u202f234,56 ₽"},
        {"textStyle": "ORIGINAL_PRICE", "text": "1 500 ₽"},
    ]}}]
    if legacy:
        states = [{"atom": {"textAtom": {"text": "Книга &amp; чай"}}},
                  {"atom": {"price": {"price": "1 234,56 ₽", "originalPrice": "1 500 ₽"}}}]
    card = {"sku": 42, "action": {"link": "https://untrusted.example/product/42/"}, "mainState": states}
    widget = {"items": [None, card, card, {"sku": 45}]}
    transport = StubTransport({"widgetStates": {"tileGridDesktop-1": json.dumps(widget) if string_widget else widget}})
    result = OzonProvider(transport).search("книга & чай", 4)
    assert len(result) == 1
    assert result[0].title == "Книга & чай"
    assert result[0].price == 123456 and result[0].original_price == 150000
    assert result[0].url == "https://www.ozon.ru/product/42/"
    assert parse_qs(transport.calls[0][1]["url"].split("?", 1)[1])["text"] == ["книга & чай"]


@pytest.mark.parametrize("payload", [{}, {"widgetStates": {}}, {"widgetStates": {"tileGridDesktop-x": "bad"}},
                                         {"widgetStates": {"searchResultsV2-x": {"items": [{"sku": 1}]}}}])
def test_ozon_unrecognized_response_is_not_empty_success(payload):
    with pytest.raises(ProviderError, match="invalid_response"):
        OzonProvider(StubTransport(payload)).search("книга", 4)


def test_ozon_photos_skip_bad_tiles_and_preserve_cards():
    item = {"sku": 42, "mainState": [{"text": "Кружка"}, {"price": {"price": "500 ₽"}}]}
    url = "https://ir.ozone.ru/s3/multimedia/a.jpg"
    item["tileImage"] = {"items": [None, {"image": "javascript:x"}, {"image": {"link": url}}]}
    assert OzonProvider.parse_item(item).image_url == url
    item["tileImage"] = "broken"
    assert OzonProvider.parse_item(item).image_url is None
    item["images"] = [{"url": url}]
    assert OzonProvider.parse_item(item).image_url == url


def test_wb_photo_from_json_and_unsafe_domains():
    raw = {"id": 42, "name": "Кружка", "salePriceU": 100}
    for unsafe in ("https://wb.ru.evil.test/a", "https://evil.test@wb.ru/a", "http://wb.ru/a"):
        assert WildberriesProvider.parse_item(dict(raw, image=unsafe)).image_url is None
    raw["photos"] = ["//basket-01.wbbasket.ru/vol0/part0/42/images/big/1.webp"]
    assert WildberriesProvider.parse_item(raw).image_url == "https:" + raw["photos"][0]


def test_explicit_empty_results():
    assert WildberriesProvider(StubTransport({"products": []})).search("x", 4) == []
    assert OzonProvider(StubTransport({"widgetStates": {"tileGridDesktop-x": {"items": []}}})).search("x", 4) == []


@pytest.mark.parametrize("raw,expected", [("1 234 ₽", 123400), ("0,01 ₽", 1), ("12.99 ₽", 1299),
                                        ("от 100 ₽", None), ("нет", None), ("12.345", None)])
def test_money_conversion(raw, expected):
    assert rubles_to_minor(raw) == expected


@pytest.mark.parametrize("failure,code", [
    (HTTPError("https://example.test/", 403, "secret", {}, BytesIO()), "access_denied"),
    (HTTPError("https://example.test/", 429, "secret", {}, BytesIO()), "rate_limited"),
    (HTTPError("https://example.test/", 302, "secret", {}, BytesIO()), "redirect_rejected"),
    (TimeoutError("secret"), "timeout"), (URLError("secret"), "network_error"),
])
def test_transport_errors_are_sanitized(monkeypatch, failure, code):
    class Opener:
        def open(self, request, timeout):
            assert timeout == 2
            raise failure
    monkeypatch.setattr("gifty.product_search.transport.build_opener", lambda *args: Opener())
    with pytest.raises(ProviderError) as error:
        JsonTransport(2).get("https://example.test/", {"query": "книга"})
    assert str(error.value) == code


@pytest.mark.parametrize("body", [b"<html>captcha</html>", b"[]", b"x" * (5 * 1024 * 1024 + 1)])
def test_transport_rejects_bad_or_large_responses(monkeypatch, body):
    class Opener:
        def open(self, request, timeout):
            return BytesIO(body)
    monkeypatch.setattr("gifty.product_search.transport.build_opener", lambda *args: Opener())
    with pytest.raises(ProviderError):
        JsonTransport().get("https://example.test/", {})


def test_cookie_not_forwarded_on_redirect():
    assert NoRedirects().redirect_request(None, None, 302, "", {}, "https://other.example") is None


@pytest.mark.parametrize("mode", ["auto", "bhapi"])
def test_wb_bhapi_search_through_flask(instance_dir, monkeypatch, mode):
    monkeypatch.setenv("BHAPI_TOKEN", "test-token")
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://", "WB_MODE": mode},
                     instance_path=str(instance_dir))
    calls = []

    class Opener:
        def open(self, request, timeout):
            calls.append(request)
            card = {"id": 537724276, "description": "Аэрогриль", "price": 6381.0,
                    "rating": 4.9, "feedbacks": 2780}
            items = [card, card, {}, dict(card, id=22, price=499.95), dict(card, id=33)]
            return BytesIO(json.dumps({"status": "ok", "data": {"products": items}}).encode())

    monkeypatch.setattr("gifty.product_search.transport.build_opener", lambda *args: Opener())
    response = app.test_client().post("/api/v1/products/search", json={
        "queries": ["аэрогриль"], "marketplaces": ["wb"], "limit": 2,
    })
    assert response.status_code == 200 and len(calls) == 1
    request = calls[0]
    assert request.full_url == "https://bhapi.ru/wb/api/v1/search"
    assert request.get_method() == "POST" and request.get_header("X-api-token") == "test-token"
    assert json.loads(request.data) == {"query": "аэрогриль", "page": 1, "max_links": 2, "sort": "popular"}
    products = response.json["results"][0]["marketplaces"]["wb"]["products"]
    assert [p["price"] for p in products] == [638100, 49995]
    assert products[0]["url"] == "https://www.wildberries.ru/catalog/537724276/detail.aspx"
    assert products[0]["reviews_count"] == 2780
    assert "test-token" not in response.text


def test_explicit_wb_bhapi_mode_requires_token(instance_dir, monkeypatch):
    monkeypatch.delenv("BHAPI_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="WB_MODE=bhapi requires BHAPI_TOKEN"):
        create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://", "WB_MODE": "bhapi"},
                   instance_path=str(instance_dir))


@pytest.mark.parametrize("token,expected", [("", "access_denied"), ("test-token", "bhapi_access_denied")])
def test_wb_provider_selection_and_denial(instance_dir, monkeypatch, token, expected):
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://", "BHAPI_TOKEN": token},
                     instance_path=str(instance_dir))
    calls = []

    class Opener:
        def open(self, request, timeout):
            calls.append(request)
            raise HTTPError(request.full_url, 403, "test-token", {}, BytesIO())

    monkeypatch.setattr("gifty.product_search.transport.build_opener", lambda *args: Opener())
    response = app.test_client().post("/api/v1/products/search", json={
        "queries": ["книга"], "marketplaces": ["wb"],
    })
    assert len(calls) == 1 and calls[0].host == ("bhapi.ru" if token else "search.wb.ru")
    assert calls[0].get_header("X-api-token") == (token or None)
    assert response.status_code == 502 and "test-token" not in response.text
    assert response.json["results"][0]["marketplaces"]["wb"]["error"]["code"] == expected


def test_transport_encodes_query_and_parses_json(monkeypatch):
    class Opener:
        def open(self, request, timeout):
            assert parse_qs(request.full_url.split("?", 1)[1])["query"] == ["книга & чай"]
            assert request.get_header("Cookie") == "test-cookie"
            assert "test-cookie" not in request.full_url
            return BytesIO(b'{"products": []}')
    monkeypatch.setattr("gifty.product_search.transport.build_opener", lambda *args: Opener())
    assert JsonTransport().get("https://example.test/", {"query": "книга & чай"},
                               {"Cookie": "test-cookie"}) == {"products": []}


@pytest.mark.parametrize("payload", [{}, {"data": None}, {"products": "bad"},
                                      {"products": [{"id": 12, "name": "Без цены"}]}])
def test_wb_unrecognized_response_is_not_empty_success(payload):
    with pytest.raises(ProviderError, match="invalid_response"):
        WildberriesProvider(StubTransport(payload)).search("книга", 4)


@pytest.mark.parametrize("config", [
    {"PRODUCT_SEARCH_LIMIT": 0}, {"PRODUCT_SEARCH_LIMIT": True},
    {"PRODUCT_SEARCH_LIMIT": 4.5}, {"PRODUCT_SEARCH_TIMEOUT": "nan"},
    {"PRODUCT_SEARCH_TIMEOUT": 0}, {"PRODUCT_SEARCH_TIMEOUT": 31},
])
def test_invalid_server_configuration_fails_clearly(instance_dir, config):
    with pytest.raises(RuntimeError, match="PRODUCT_SEARCH_LIMIT"):
        create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://", **config},
                   instance_path=str(instance_dir))


def test_yandex_is_opt_in_and_preserves_offer_context(monkeypatch):
    config = {"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://",
              "BHAPI_TOKEN": "wb-only", "YANDEX_MARKET_BHAPI_TOKEN": ""}
    payload = {"queries": ["кофе"], "marketplaces": ["yandex"]}
    client = create_app(config).test_client()
    assert client.post("/api/v1/products/search", json=payload).status_code == 400
    app = create_app(dict(config, YANDEX_MARKET_BHAPI_TOKEN="test-yandex"))
    url = "https://market.yandex.ru/card/coffee/0123?do-waremd5=offer123"
    card = {"item_id": "0123", "title": "Кофе", "product_url": url, "price": 510.45,
            "currency": "RUB", "price_type": "yandex_pay", "rating": 4.7}
    data = {"query": "кофе", "items": [dict(card, product_url="https://other.example/card/coffee/0123"),
                                     dict(card, currency=None), dict(card, price=None), card, card]}

    def post(self, endpoint, body, headers):
        assert endpoint == "https://bhapi.ru/yamarket/api/v1/search"
        assert headers == {"X-API-Token": "test-yandex"}
        assert body == {"query": "кофе", "page": 1, "include_filters": False}
        return {"status": "ok", "data": data}

    monkeypatch.setattr(JsonTransport, "post", post)
    client = app.test_client()
    result = client.post("/api/v1/products/search", json=payload).json
    products = result["results"][0]["marketplaces"]["yandex"]["products"]
    assert len(products) == 1 and products[0]["external_id"] == "0123"
    assert products[0]["price"] == 51045 and products[0]["url"] == url
    assert products[0]["price_condition"] == "yandex_pay" and products[0]["rating"] == 4.7
    assert products[0]["reviews_count"] is None
    data["items"] = []
    assert client.post("/api/v1/products/search", json=payload).status_code == 502
    data["pagination"] = {"total": 0}
    empty = client.post("/api/v1/products/search", json=payload).json
    assert empty["results"][0]["marketplaces"]["yandex"]["status"] == "empty"

    def no_network(self, query, limit):
        return []

    for name in ("wb", "ozon"):
        monkeypatch.setattr(type(app.extensions["product_search"].providers[name]), "search", no_network)
    default = client.post("/api/v1/products/search", json={"queries": ["кофе"]}).json
    assert set(default["results"][0]["marketplaces"]) == {"wb", "ozon"}
