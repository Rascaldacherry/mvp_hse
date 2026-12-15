import math
import os

from .contracts import MAX_LIMIT
from .controller import product_search
from .providers.avito import AvitoProvider
from .providers.ozon import OzonProvider
from .providers.public_pages import PublicPages
from .providers.wb import WildberriesProvider
from .providers.wb_bhapi import BhapiWildberriesProvider
from .providers.wb_browser import BrowserWildberriesProvider
from .providers.yandex import YandexMarketProvider
from .service import ProductSearchService
from .transport import JsonTransport


def init_app(app):
    app.config.setdefault("PRODUCT_SEARCH_LIMIT", os.getenv("PRODUCT_SEARCH_LIMIT", "4"))
    app.config.setdefault("PRODUCT_SEARCH_TIMEOUT", os.getenv("PRODUCT_SEARCH_TIMEOUT", "10"))
    app.config.setdefault("WB_DEST", os.getenv("WB_DEST", "-1257786"))
    app.config.setdefault("OZON_COOKIE", os.getenv("OZON_COOKIE", ""))
    try:
        if type(app.config["PRODUCT_SEARCH_LIMIT"]) not in {str, int}:
            raise ValueError
        limit = int(app.config["PRODUCT_SEARCH_LIMIT"])
        timeout = float(app.config["PRODUCT_SEARCH_TIMEOUT"])
        if not 1 <= limit <= MAX_LIMIT or not math.isfinite(timeout) or not 0 < timeout <= 30:
            raise ValueError
    except (ValueError, TypeError):
        raise RuntimeError("PRODUCT_SEARCH_LIMIT must be 1..20; PRODUCT_SEARCH_TIMEOUT must be >0 and <=30.") from None
    app.config["PRODUCT_SEARCH_LIMIT"] = limit
    transport = JsonTransport(timeout=timeout)
    window = app.config.get("PRODUCT_SEARCH_WINDOW", os.getenv("PRODUCT_SEARCH_WINDOW"))
    if window is not None and window not in ("visible", "headless"):
        raise RuntimeError("PRODUCT_SEARCH_WINDOW must be visible or headless.")
    token = app.config.get("BHAPI_TOKEN", os.getenv("BHAPI_TOKEN", "")).strip()
    mode = app.config.get("WB_MODE", os.getenv("WB_MODE", "auto"))
    if mode == "browser":
        if app.config["APP_ENV"] != "development":
            raise RuntimeError("WB_MODE=browser requires APP_ENV=development.")
        # WB may return cards in a minimized Chrome window even when headless has no results.
        wb_window = app.config.get("WB_BROWSER_WINDOW", os.getenv("WB_BROWSER_WINDOW", window or "minimized"))
        wb = BrowserWildberriesProvider(timeout, wb_window)
    elif mode == "bhapi" or (mode == "auto" and token):
        if not token:
            raise RuntimeError("WB_MODE=bhapi requires BHAPI_TOKEN.")
        wb = BhapiWildberriesProvider(transport, token)
    elif mode in {"auto", "direct"}:
        wb = WildberriesProvider(transport, dest=app.config["WB_DEST"])
    else:
        raise RuntimeError("WB_MODE must be auto, bhapi, direct or browser.")
    providers = {
        "avito": AvitoProvider(
            transport,
            token=app.config.get("AVITO_ACCESS_TOKEN", os.getenv("AVITO_ACCESS_TOKEN", "")).strip(),
            feed=app.config.get("AVITO_FEED_PATH", os.getenv("AVITO_FEED_PATH", "")),
        ),
        "wb": wb,
        "ozon": OzonProvider(transport, cookie=app.config["OZON_COOKIE"]),
    }
    yandex_token = app.config.get("YANDEX_MARKET_BHAPI_TOKEN", os.getenv("YANDEX_MARKET_BHAPI_TOKEN", "")).strip()
    if yandex_token:
        providers["yandex"] = YandexMarketProvider(transport, yandex_token)
    for shop in ("ozon", "avito"):
        key = shop.upper() + "_MODE"
        source = app.config.get(key, os.getenv(key, "default"))
        if source == "browser":
            if app.config["APP_ENV"] != "development":
                raise RuntimeError(f"{key}=browser requires APP_ENV=development.")
            providers[shop] = PublicPages(shop, timeout, headless=window != "visible")
        elif source != "default":
            raise RuntimeError(f"{key} must be default or browser.")
    app.extensions["product_search"] = ProductSearchService(providers)
    app.register_blueprint(product_search)
