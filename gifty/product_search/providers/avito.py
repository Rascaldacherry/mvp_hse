"""Read active listings of a connected seller or a permitted multi-seller export."""
import json
import re
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from ..contracts import ProductResult, ProviderError
from ..ranking import CITIES, expand_query, normalize, relevance
from ..transport import MAX_RESPONSE_BYTES
from .common import identifier, product_image, rating, text


ITEMS_URL = "https://api.avito.ru/core/v1/items"


@dataclass(frozen=True)
class AvitoProduct(ProductResult):
    city: str | None = None
    seller_name: str | None = None
    seller_rating: float | None = None
    condition: str | None = None
    is_handmade: bool | None = None
    is_personalizable: bool | None = None
    relevance_score: int | None = None


def safe_url(value, item_id):
    value = text(value)
    try:
        parts = urlsplit(value)
        if (parts.scheme != "https" or parts.netloc != parts.hostname or "\\" in value
                or any(c.isspace() for c in value)):
            return None
        if parts.hostname not in {"avito.ru", "www.avito.ru", "m.avito.ru"}:
            return None
        if re.fullmatch(r"/(?:[a-zA-Z0-9_/-]*[_/])?" + item_id + "/?", parts.path):
            return f"https://www.avito.ru{parts.path}"
    except ValueError:
        pass
    return None


def city_only(raw):
    city = text(raw.get("city"))
    if not city:
        parts = text(raw.get("address")).split(",")
        city = parts[0].strip()
        if len(parts) > 1 and re.search(r"область|край|республика|округ", city, re.I):
            city = parts[1].strip()
    city = re.sub(r"^г\.\s*", "", city)
    if re.search(r"\b(улица|ул|проспект|дом|пер|шоссе|район|д)\b", city, re.I):
        return None
    return city if re.fullmatch(r"[а-яА-ЯёЁa-zA-Z][а-яА-ЯёЁa-zA-Z -]{0,79}", city) else None


def time_field(raw, key):
    if raw.get(key) is None:
        return None
    value = datetime.fromisoformat(raw[key])
    if value.tzinfo is None:
        raise ValueError
    return value


def parse_item(raw):
    item_id = identifier(raw.get("id"))
    rubles = raw.get("price")
    title = text(raw.get("title"))
    if not item_id or not title or len(title) > 300 or type(rubles) is not int or not 0 < rubles <= 10**9:
        return None
    url = safe_url(raw.get("url"), item_id)
    if not url:
        return None
    seller_rating = raw.get("seller_rating")
    return AvitoProduct(
        marketplace="avito", external_id=item_id, title=title, price=rubles * 100, url=url,
        city=city_only(raw), image_url=product_image("avito", raw),
        seller_name=text(raw.get("seller_name")) or None,
        seller_rating=rating(seller_rating) if type(seller_rating) in (float, int, str) else None,
        condition=raw.get("condition") if raw.get("condition") in ("new", "used") else None,
        is_handmade=raw.get("is_handmade") if type(raw.get("is_handmade")) is bool else None,
        is_personalizable=raw.get("is_personalizable") if type(raw.get("is_personalizable")) is bool else None,
    )


class AvitoProvider:
    def __init__(self, transport, token="", feed=""):
        self.transport, self.token, self.feed = transport, token, feed

    def load(self):
        if self.feed:
            try:
                with Path(self.feed).open("rb") as stream:
                    content = stream.read(MAX_RESPONSE_BYTES + 1)
                if len(content) > MAX_RESPONSE_BYTES:
                    raise ProviderError("response_too_large")
                return json.loads(content)
            except OSError:
                raise ProviderError("avito_feed_unavailable") from None
            except (ValueError, RecursionError):
                raise ProviderError("invalid_response") from None
        if not self.token:
            raise ProviderError("avito_not_configured")
        return self.transport.get(ITEMS_URL, {"status": "active", "per_page": 99, "page": 1},
                                  {"Authorization": f"Bearer {self.token}"})

    def search_batch(self, filters):
        return self.rank(self.load(), filters)

    @staticmethod
    def rank(data, filters):
        items = data.get("resources") if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise ProviderError("invalid_response")
        now = datetime.now(timezone.utc)
        candidates = []
        recognized = False
        for raw in items:
            if not isinstance(raw, dict):
                continue
            if raw.get("status") in ("removed", "old", "blocked", "rejected"):
                recognized = True
                continue
            if raw.get("status") != "active":
                continue
            try:
                end = time_field(raw, "finish_time")
                updated = time_field(raw, "updated_at")
                product = parse_item(raw)
            except (TypeError, ValueError, OverflowError):
                continue
            if product:
                recognized = True
                if not end or end > now:
                    candidates.append((product, updated))
            elif raw.get("price") is None and identifier(raw.get("id")):
                recognized = True
        if items and not recognized:
            raise ProviderError("invalid_response")

        results, seen = {}, set()
        for query in filters.queries:
            phrases = expand_query(query)
            ranked = []
            for product, updated in candidates:
                score = relevance(product, phrases, filters, updated, now)
                if score is not None:
                    ranked.append(replace(product, relevance_score=score))
            results[query] = []
            for product in sorted(ranked, key=lambda p: p.relevance_score, reverse=True):
                if product.external_id not in seen:
                    seen.add(product.external_id)
                    results[query].append(product)
                    if len(results[query]) == filters.limit:
                        break
        return results


class SavedAvitoPage:
    """A single browser-selected snapshot, never shared between visitors."""

    def __init__(self, rows):
        self.rows = rows

    def search_batch(self, filters):
        items = []
        cities = {slug: name.capitalize() for name, slug in CITIES.items()}
        for row in self.rows:
            if not isinstance(row, dict):
                continue
            url = text(row.get("url"))
            if url.startswith("/") and not url.startswith("//"):
                url = "https://www.avito.ru" + url
            try:
                path = urlsplit(url).path
            except ValueError:
                continue
            match = re.search(r"[_/](\d+)/?$", path)
            if not match or not safe_url(url, match[1]):
                continue
            city = cities.get(path.split("/")[1])
            if not city and row.get("city"):
                city = city_only(row)
            if city and filters.city and normalize(city) == normalize(filters.city):
                city = filters.city
            items.append({
                "id": match[1], "url": url, "city": city, "title": row.get("title"),
                "price": row.get("price"), "image_url": row.get("image_url"), "status": "active",
            })
        if not items:
            raise ProviderError("invalid_response")
        return AvitoProvider.rank({"resources": items}, filters)
