import re
from urllib.parse import urlsplit

from ..contracts import ProductResult, ProviderError
from .common import collect_products, identifier, image_url, rating, rubles_to_minor, text


SEARCH_URL = "https://bhapi.ru/yamarket/api/v1/search"


class YandexMarketProvider:
    def __init__(self, transport, token):
        self.transport = transport
        self.token = token

    def search(self, query, limit):
        try:
            response = self.transport.post(SEARCH_URL, {
                "query": query, "page": 1, "include_filters": False,
            }, {"X-API-Token": self.token})
        except ProviderError as exc:
            if exc.code == "access_denied":
                raise ProviderError("yandex_access_denied") from None
            raise
        if response.get("status") != "ok":
            raise ProviderError("upstream_error")
        data = response.get("data")
        items = data.get("items") if isinstance(data, dict) else None
        if not isinstance(items, list) or data.get("query") != query:
            raise ProviderError("invalid_response")
        if not items:
            pagination = data.get("pagination")
            if not isinstance(pagination, dict) or pagination.get("total") != 0:
                raise ProviderError("invalid_response")
        return collect_products(items, self.parse_item, limit)

    @staticmethod
    def parse_item(raw):
        external_id = identifier(raw.get("item_id"))
        title = text(raw.get("title"))
        price = rubles_to_minor(str(raw.get("price")))
        if not external_id or not title or not price or raw.get("currency") != "RUB":
            return None
        url = raw.get("product_url")
        if not isinstance(url, str):
            return None
        parts = urlsplit(url)
        if (parts.scheme != "https" or parts.netloc != "market.yandex.ru"
                or not re.fullmatch(rf"/card/[^/]+/{external_id}/?", parts.path)):
            return None
        return ProductResult(
            marketplace="yandex", external_id=external_id, title=title, url=url,
            price=price, image_url=image_url(raw.get("image_url")), rating=rating(raw.get("rating")),
            price_condition="yandex_pay" if raw.get("price_type") == "yandex_pay" else None,
        )
