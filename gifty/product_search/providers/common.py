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
