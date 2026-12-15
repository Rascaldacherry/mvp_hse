import math
import re
from decimal import Decimal, InvalidOperation
from html import unescape
from urllib.parse import urlsplit

from ..contracts import ProviderError


def text(value):
    return unescape(value).strip() if isinstance(value, str) else ""


def identifier(value):
    value = str(value) if type(value) is int else value
    return value if isinstance(value, str) and value.isascii() and value.isdigit() else None


def minor_units(value):
    return value if type(value) is int and value >= 0 else None


def rubles_to_minor(value):
    if not isinstance(value, str):
        return None
    value = re.sub(r"\s", "", unescape(value)).replace("₽", "").replace(",", ".")
    if not re.fullmatch(r"\d+(?:\.\d{1,2})?", value):
        return None
    try:
        return int(Decimal(value) * 100)
    except (InvalidOperation, ValueError):
        return None


def rating(value):
    try:
        result = float(value)
        return result if math.isfinite(result) and 0 <= result <= 5 else None
    except (TypeError, ValueError):
        return None


def image_url(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = urlsplit(value)
        if parsed.scheme == "https" and parsed.hostname and not parsed.username:
            return value
    except ValueError:
        pass
    return None


IMAGE_DOMAINS = {
    "wb": ("wbbasket.ru", "wildberries.ru", "wb.ru", "wbstatic.net"),
    "ozon": ("ozone.ru", "ozon.ru", "ozonusercontent.com"),
    "avito": ("avito.st", "avito.ru"),
}


def product_image(marketplace, raw):
    """Pick a photo from this listing only. Never fetch image URLs on the server."""
    tile = raw.get("tileImage")
    candidates = [tile.get("items") if isinstance(tile, dict) else None]
    candidates.extend(raw.get(key) for key in (
        "image_url", "imageUrl", "primary_image", "primaryImage", "coverImage",
        "image", "images", "photo", "photos", "pictures",
    ))
    for group in candidates:
        for item in group if isinstance(group, list) else [group]:
            if isinstance(item, dict):
                item = item.get("image") or item
            if isinstance(item, dict):
                item = item.get("link") or item.get("url") or item.get("src")
            value = text(item)
            if not value or "\\" in value or any(c.isspace() for c in value):
                continue
            if value.startswith("//"):
                value = "https:" + value
            try:
                parts = urlsplit(value)
            except ValueError:
                continue
            if parts.scheme != "https" or not parts.hostname or parts.netloc.lower() != parts.hostname:
                continue
            if any(parts.hostname == d or parts.hostname.endswith("." + d) for d in IMAGE_DOMAINS[marketplace]):
                return value
    return None


def collect_products(items, parse_item, limit):
    products, seen = [], set()
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            product = parse_item(item)
        except (AttributeError, TypeError, ValueError, IndexError, KeyError):
            # One malformed card must not discard the rest of the response.
            continue
        if product is not None and product.external_id not in seen:
            seen.add(product.external_id)
            products.append(product)
            if len(products) == limit:
                break
    if items and not products:
        raise ProviderError("invalid_response")
    return products
