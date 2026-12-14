from types import SimpleNamespace

import pytest

from gifty import create_app
from gifty.product_search.contracts import parse_search
from gifty.product_search.providers.public_pages import PublicPages


def test_browser_defaults_keep_wb_minimized_and_other_shops_headless(instance_dir):
    config = dict(APP_ENV="development", SQLALCHEMY_DATABASE_URI="sqlite://",
                  WB_MODE="browser", OZON_MODE="browser", AVITO_MODE="browser",
                  PRODUCT_SEARCH_TIMEOUT=30)
    providers = create_app(config, instance_path=str(instance_dir)).extensions["product_search"].providers
    assert providers["wb"].window == "minimized"
    assert providers["ozon"].headless and providers["avito"].headless
    assert all(providers[shop].timeout_ms == 30000 for shop in ("wb", "ozon", "avito"))


@pytest.mark.parametrize("window", ["visible", "headless"])
def test_shared_window_setting(instance_dir, window):
    config = dict(APP_ENV="development", SQLALCHEMY_DATABASE_URI="sqlite://",
                  WB_MODE="browser", OZON_MODE="browser", AVITO_MODE="browser",
                  PRODUCT_SEARCH_WINDOW=window)
    providers = create_app(config, instance_path=str(instance_dir)).extensions["product_search"].providers
    assert providers["wb"].window == window
    assert providers["ozon"].headless == providers["avito"].headless == (window == "headless")
    config["WB_BROWSER_WINDOW"] = "minimized"
    providers = create_app(config, instance_path=str(instance_dir)).extensions["product_search"].providers
    assert providers["wb"].window == "minimized"
    assert providers["ozon"].headless == (window == "headless")


@pytest.fixture
def app(instance_dir):
    return create_app(dict(APP_ENV="development", TESTING=True, SQLALCHEMY_DATABASE_URI="sqlite://",
                           WB_MODE="direct", OZON_MODE="browser", AVITO_MODE="browser"),
                      instance_path=str(instance_dir))


@pytest.mark.parametrize("shop,status,expected", [
    ("avito", 429, "rate_limited"), ("ozon", 403, "access_denied"),
])
def test_block_stops_remaining_navigation_and_keeps_links(app, monkeypatch, shop, status, expected):
    provider = app.extensions["product_search"].providers[shop]
    assert isinstance(provider, PublicPages)
    calls = []

    def goto(url, wait_until):
        calls.append(url)
        return SimpleNamespace(status=status, ok=False)

    page = SimpleNamespace(goto=goto)
    monkeypatch.setattr(provider, "search_batch", lambda filters: provider.read_batch(page, filters))
    response = app.test_client().post("/api/v1/products/search", json={
        "queries": ["кружка", "свеча"], "marketplaces": [shop],
    })
    assert response.status_code == 502 and len(calls) == 1
    for row in response.json["results"]:
        result = row["marketplaces"][shop]
        assert result["error"]["code"] == expected and not result["products"]
        assert result["search_links"][0]["url"].startswith(f"https://www.{shop}.ru/")


def test_public_page_keeps_success_before_block():
    provider = PublicPages("ozon", 10)
    statuses = iter([200, 403])
    page = SimpleNamespace()
    rows = [{"url": f"/product/test-{i}/", "title": "Кружка", "price": f"{i}00 ₽"}
            for i in range(1, 8)]

    def goto(url, wait_until):
        page.url = url
        status = next(statuses)
        return SimpleNamespace(status=status, ok=status == 200)

    page.goto = goto
    page.wait_for_function = lambda *a, **kw: SimpleNamespace(json_value=lambda: {"items": rows})
    result = provider.read_batch(page, parse_search({
        "queries": ["кружка", "чашка", "ваза"], "budget_min": 200, "budget_max": 500,
    }, 4))
    assert [item.external_id for item in result["кружка"]] == ["2", "3", "4", "5"]
    assert result["чашка"].code == result["ваза"].code == "access_denied"


def test_saved_ozon_cards_and_untrusted_url(app):
    card = {"title": "Керамическая кружка", "price": "1 234,50 ₽", "cardPrice": True,
            "url": "/product/cup-456/", "image_url": "https://ir.ozone.ru/s3/cup.jpg"}
    bad = dict(card, url="https://other.example/product/789/")
    payload = {"search": {"queries": ["кружка"], "budget_max": 1500}, "items": [bad, card, card]}
    client = app.test_client()
    url = "/api/v1/products/ozon/preview"
    response = client.post(url, json=payload)
    result = response.json["results"][0]["marketplaces"]["ozon"]
    assert result["count"] == 1
    product = result["products"][0]
    assert product["price"] == 123450 and product["price_condition"] == "ozon_card"
    assert product["url"] == "https://www.ozon.ru/product/456/"
    assert product["image_url"] == card["image_url"]
    assert client.post(url, json=dict(payload, items=[bad])).status_code == 422


@pytest.mark.parametrize("key", ["OZON_MODE", "AVITO_MODE"])
def test_public_browser_for_development_only(instance_dir, key):
    config = {"APP_ENV": "production", "SQLALCHEMY_DATABASE_URI": "sqlite://",
              "WB_MODE": "direct", key: "browser"}
    with pytest.raises(RuntimeError, match="development"):
        create_app(config, instance_path=str(instance_dir))
