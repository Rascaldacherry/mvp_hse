from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest

from gifty import create_app
from gifty.product_search.contracts import ProductResult, ProviderError
from gifty.product_search.providers.wb_browser import (
    BrowserWildberriesProvider, attach_photos, matches_search, parse_visible_card,
)


@pytest.mark.parametrize("partial", [False, True])
def test_wb_photos_by_article_even_when_some_do_not_load(partial):
    products = [ProductResult("wb", i, "Кружка", "https://www.wildberries.ru/", 10000)
                for i in ("42", "51")]
    url = "https://basket-41.wbbasket.ru/vol0/part0/51/images/c516x688/1.webp"

    class Page:
        def wait_for_function(self, script, arg, timeout):
            assert arg["ids"] == ["42", "51"] and timeout == 2500
            if partial:
                raise TimeoutError
            return SimpleNamespace(json_value=lambda: {"51": url, "42": url.replace("/51/", "/42/")})

        def evaluate(self, script, arg):
            assert arg["partial"]
            return {"51": url}

    first, second = attach_photos(Page(), products, 2500)
    assert second.image_url == url
    assert first.image_url == (None if partial else url.replace("/51/", "/42/"))


def test_browser_search_filters_other_responses():
    url = "https://www.wildberries.ru/__internal/search/exactmatch/ru/common/v18/search?query=Book+set"
    assert matches_search(url, "book set")
    assert not matches_search(url, "book")
    assert not matches_search(url + "&curr=usd", "book set")
    assert not matches_search(url + "&page=2", "book set")
    assert not matches_search(url.replace("www.wildberries.ru", "example.org"), "book set")


def test_browser_search_uses_wb_cards_and_limit():
    query = "кофе & чай"
    items = [{"id": n, "name": "Книга", "sizes": [{"price": {"product": 54999}}]}
             for n in (1, 1, 2, 3, 4, 5)]
    response = SimpleNamespace(status=200, body=lambda: b"{}", json=lambda: {"products": items})

    class Page:
        def on(self, event, callback):
            self.callback = callback

        def wait_for_event(self, event, predicate, timeout=None):
            if timeout == 75000:
                return SimpleNamespace(status=200)
            return response

        def goto(self, url, wait_until):
            assert parse_qs(urlsplit(url).query) == {"search": [query]}
            return SimpleNamespace(status=498)

    products = BrowserWildberriesProvider.read_page(Page(), query, 4)
    assert [product.external_id for product in products] == ["1", "2", "3", "4"]
    assert all(product.price == 54999 for product in products)
    response.status = 498
    with pytest.raises(ProviderError, match="access_denied"):
        BrowserWildberriesProvider.read_page(Page(), query, 4)


def test_498_no_reload_does_not_repeat_search():
    class BlockedPage:
        def on(self, event, callback):
            pass

        def goto(self, url, wait_until):
            return SimpleNamespace(status=498)

        def wait_for_event(self, event, predicate, timeout):
            assert timeout == 75000
            raise TimeoutError

    with pytest.raises(ProviderError, match="access_denied"):
        BrowserWildberriesProvider.read_page(BlockedPage(), "книга", 4)


def test_wallet_price_is_explicit_and_in_kopecks():
    card = {"id": "265174587", "title": "Гранд-отель чувств", "price": "503 ₽", "wallet": True}
    product = parse_visible_card(card).to_dict()
    assert product["price"] == 50300 and product["price_condition"] == "wb_wallet"
    assert parse_visible_card(dict(card, price="503 ₸")) is None


def test_browser_mode_explicit_and_local_only(instance_dir):
    config = dict(WB_MODE="browser", APP_ENV="development", BHAPI_TOKEN="unused",
                  SQLALCHEMY_DATABASE_URI="sqlite://")
    app = create_app(config, instance_path=str(instance_dir))
    assert isinstance(app.extensions["product_search"].providers["wb"], BrowserWildberriesProvider)
    with pytest.raises(RuntimeError, match="development"):
        create_app(dict(config, APP_ENV="production"), instance_path=str(instance_dir))


@pytest.mark.parametrize("window", ["minimized", "headless", "visible"])
def test_window_mode_only_minimizes_own_blank_tab(window):
    calls = []

    def send(method, params=None):
        calls.append((method, params))
        if method == "Browser.getWindowForTarget":
            return {"windowId": 17, "bounds": {"windowState": "normal"}}

    session = SimpleNamespace(send=send, detach=lambda: calls.append("detach"))
    page = SimpleNamespace(context=SimpleNamespace(new_cdp_session=lambda tab: session),
                           set_default_timeout=lambda ms: None)
    browser = SimpleNamespace(new_page=lambda **kwargs: page)
    assert BrowserWildberriesProvider(10, window).open_tab(browser) is page
    if window == "minimized":
        assert calls == [
            ("Browser.getWindowForTarget", None),
            ("Browser.setWindowBounds", {"windowId": 17, "bounds": {"windowState": "minimized"}}),
            "detach",
        ]
    else:
        assert not calls


def test_wb_window_config(instance_dir):
    config = dict(WB_MODE="browser", APP_ENV="development", SQLALCHEMY_DATABASE_URI="sqlite://")
    for override, expected in [({}, "minimized"), ({"WB_BROWSER_WINDOW": "visible"}, "visible")]:
        app = create_app({**config, **override}, instance_path=str(instance_dir))
        assert app.extensions["product_search"].providers["wb"].window == expected
    with pytest.raises(RuntimeError, match="WB_BROWSER_WINDOW"):
        create_app(dict(config, WB_BROWSER_WINDOW="unknown"), instance_path=str(instance_dir))
