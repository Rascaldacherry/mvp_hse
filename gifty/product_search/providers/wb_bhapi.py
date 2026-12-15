from ..contracts import ProductResult, ProviderError
from .common import collect_products, identifier, minor_units, product_image, rating, rubles_to_minor, text


SEARCH_URL = "https://bhapi.ru/wb/api/v1/search"


class BhapiWildberriesProvider:
    """Opt-in WB catalogue search via BHAPI. Prices arrive in rubles."""

    def __init__(self, transport, token):
        self.transport = transport
        self.token = token

    def search(self, query, limit):
        try:
            response = self.transport.post(SEARCH_URL, {
                "query": query, "page": 1, "max_links": limit, "sort": "popular",
            }, {"X-API-Token": self.token})
        except ProviderError as exc:
            if exc.code == "access_denied":
                raise ProviderError("bhapi_access_denied") from None
            raise
        if response.get("status") != "ok":
            raise ProviderError("upstream_error")
        data = response.get("data")
        items = data.get("products") if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise ProviderError("invalid_response")
        return collect_products(items, self.parse_item, limit)

    @staticmethod
    def parse_item(raw):
        external_id = identifier(raw.get("id"))
        title = text(raw.get("description"))
        price = rubles_to_minor(str(raw.get("price")))
        if not external_id or not title or not price:
            return None
        return ProductResult(
            marketplace="wb", external_id=external_id, title=title,
            url=f"https://www.wildberries.ru/catalog/{external_id}/detail.aspx",
            image_url=product_image("wb", raw),
            price=price, rating=rating(raw.get("rating")),
            reviews_count=minor_units(raw.get("feedbacks")),
        )
