from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest

from gifty import create_app
from gifty.product_search.contracts import ProviderError
from gifty.product_search.providers.wb_browser import BrowserWildberriesProvider, matches_search, parse_visible_card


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
