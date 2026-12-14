from ..contracts import ProductResult, ProviderError
from .common import collect_products, identifier, minor_units, product_image, rating, text


SEARCH_URL = "https://search.wb.ru/exactmatch/ru/common/v18/search"


class WildberriesProvider:
    def __init__(self, transport, dest="-1257786"):
        self.transport = transport
        self.dest = dest

    def search(self, query, limit):
        data = self.transport.get(SEARCH_URL, {
            "ab_testing": "false", "appType": 1, "curr": "rub", "dest": self.dest,
            "hide_dtype": 10, "lang": "ru", "query": query, "resultset": "catalog",
            "sort": "popular", "spp": 30, "suppressSpellcheck": "false", "page": 1,
        }, {"Origin": "https://www.wildberries.ru", "Referer": "https://www.wildberries.ru/"})
        return self.parse_results(data, limit)

    @classmethod
    def parse_results(cls, data, limit):
        if not isinstance(data, dict):
            raise ProviderError("invalid_response")
        container = data.get("data", data)
        items = container.get("products") if isinstance(container, dict) else None
        if not isinstance(items, list):
            raise ProviderError("invalid_response")
        return collect_products(items, cls.parse_item, limit)

    @staticmethod
    def parse_item(raw):
        external_id, title = identifier(raw.get("id")), text(raw.get("name"))
        price, original = None, None
        for size in raw.get("sizes") or []:
            prices = size.get("price") or {}
            price = minor_units(prices.get("product"))
            if price is not None and price > 0:
                original = minor_units(prices.get("basic"))
                break
        if price is None:
            price = minor_units(raw.get("salePriceU"))
            original = minor_units(raw.get("priceU"))
        if not external_id or not title or price is None or price <= 0:
            return None
        return ProductResult(
            marketplace="wb", external_id=external_id, title=title,
            url=f"https://www.wildberries.ru/catalog/{external_id}/detail.aspx",
            image_url=product_image("wb", raw),
            price=price, original_price=original, brand=text(raw.get("brand")) or None,
            rating=rating(raw.get("reviewRating", raw.get("rating"))),
            reviews_count=minor_units(raw.get("feedbacks")),
        )
