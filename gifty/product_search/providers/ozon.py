import json
import re
from urllib.parse import urlencode, urlsplit

from ..contracts import ProductResult, ProviderError
from ..ranking import match_terms
from .common import collect_products, identifier, product_image, rubles_to_minor, text


SEARCH_URL = "https://www.ozon.ru/api/composer-api.bx/page/json/v2"


def ozon_search_url(query):
    return "https://www.ozon.ru/search/?" + urlencode({"text": query})


class OzonProvider:
    def __init__(self, transport, cookie=""):
        self.transport = transport
        self.cookie = cookie

    def search(self, query, limit):
        headers = {"Referer": "https://www.ozon.ru/"}
        if self.cookie:
            headers["Cookie"] = self.cookie
        data = self.transport.get(SEARCH_URL, {
            "url": "/search/?" + urlencode({"text": query, "from_global": "true", "page": 1}),
        }, headers)
        states = data.get("widgetStates")
        if not isinstance(states, dict):
            raise ProviderError("invalid_response")
        items, recognized = [], False
        for key, value in states.items():
            if not key.startswith(("searchResultsV2", "tileGridDesktop")):
                continue
            try:
                widget = json.loads(value) if isinstance(value, str) else value
            except ValueError:
                raise ProviderError("invalid_response") from None
            if not isinstance(widget, dict) or not isinstance(widget.get("items"), list):
                raise ProviderError("invalid_response")
            recognized = True
            items.extend(widget["items"])
        if not recognized:
            # Missing widgets may mean CAPTCHA or a schema change, not zero matches.
            raise ProviderError("invalid_response")
        return collect_products(items, self.parse_item, limit)

    @staticmethod
    def parse_item(raw):
        link = text((raw.get("action") or {}).get("link") or raw.get("link"))
        path = urlsplit(link).path
        match = re.fullmatch(r"/product/(?:[^/]*-)?(\d+)/?", path)
        external_id = identifier(raw.get("sku")) or (match.group(1) if match else None)
        title, price, original = "", None, None
        for state in raw.get("mainState") or []:
            atom = state.get("atom") or state
            name = atom.get("textAtom") or atom.get("text")
            candidate = text(name.get("text")) if isinstance(name, dict) else text(name)
            if candidate and "₽" not in candidate and not title:
                title = candidate
            for entry in (atom.get("priceV2") or {}).get("price") or []:
                if entry.get("textStyle") == "PRICE":
                    price = rubles_to_minor(entry.get("text"))
                elif entry.get("textStyle") == "ORIGINAL_PRICE":
                    original = rubles_to_minor(entry.get("text"))
            legacy = atom.get("price")
            if isinstance(legacy, dict) and price is None:
                price = rubles_to_minor(legacy.get("price"))
                original = rubles_to_minor(legacy.get("originalPrice"))
        if not external_id or not title or price is None or price <= 0:
            return None
        return ProductResult(
            marketplace="ozon", external_id=external_id, title=title,
            url=f"https://www.ozon.ru/product/{external_id}/",
            price=price, original_price=original, image_url=product_image("ozon", raw),
        )


def page_item(row):
    link = urlsplit(text(row.get("url")))
    if link.netloc or link.scheme:
        if link.scheme != "https" or link.netloc not in ("www.ozon.ru", "ozon.ru"):
            return None
    match = re.fullmatch(r"/product/(?:[^/]*-)?(\d+)/?", link.path)
    title = text(row.get("title"))
    price = rubles_to_minor(row.get("price"))
    if (not match or not title or len(title) > 500 or not price or price > 10**11
            or "₽" not in row["price"]):
        return None
    return ProductResult(
        marketplace="ozon", external_id=match[1], title=title, price=price,
        url=f"https://www.ozon.ru/product/{match[1]}/", image_url=product_image("ozon", row),
        price_condition="ozon_card" if row.get("cardPrice") is True else None,
    )


class SavedOzonPage:
    def __init__(self, rows):
        self.items = collect_products(rows, page_item, 100)

    def search_batch(self, filters):
        results = {}
        for query in filters.queries:
            required = match_terms(query)
            results[query] = [
                p for p in self.items if required and required <= match_terms(p.title) and filters.in_budget(p.price)
            ][:filters.limit]
        return results
