"""Optional local Chrome reader for accessible product listings."""
from dataclasses import replace
from pathlib import Path
from threading import BoundedSemaphore
from urllib.parse import urlsplit

from ..contracts import ProviderError
from ..ranking import search_links
from .avito import SavedAvitoPage
from .common import collect_products
from .ozon import ozon_search_url, page_item


SCRIPT = Path(__file__).resolve().parents[3] / "prototype" / "marketplace-pages.js"
SLOTS = {"avito": BoundedSemaphore(1), "ozon": BoundedSemaphore(1)}


class PublicPages:
    def __init__(self, shop, timeout, *, headless=True):
        self.shop = shop
        self.headless = headless
        self.timeout_ms = max(1, int(timeout * 1000))

    def search_batch(self, filters):
        try:
            from playwright.sync_api import Error, TimeoutError, sync_playwright
        except ImportError:
            raise ProviderError("browser_unavailable") from None
        with SLOTS[self.shop]:
            try:
                with sync_playwright() as pw:
                    with pw.chromium.launch(channel="chrome", headless=self.headless,
                                            timeout=self.timeout_ms) as browser:
                        page = browser.new_page(locale="ru-RU")
                        page.set_default_timeout(self.timeout_ms)
                        return self.read_batch(page, filters, TimeoutError, Error)
            except TimeoutError:
                raise ProviderError("timeout") from None
            except Error:
                raise ProviderError("browser_unavailable") from None

    def read_batch(self, page, filters, timeout_error=TimeoutError, browser_error=OSError):
        results, seen = {}, set()
        stopped = None
        for query in filters.queries:
            if stopped:
                results[query] = ProviderError(stopped)
                continue
            try:
                url = (search_links(query, filters)[0]["url"] if self.shop == "avito"
                       else ozon_search_url(query))
                rows = self.read_page(page, url)
                if not rows:
                    results[query] = []
                    continue
                if self.shop == "avito":
                    single = replace(filters, queries=(query,), limit=100)
                    items = SavedAvitoPage(rows).search_batch(single)[query]
                else:
                    items = collect_products(rows, page_item, 100)
                products = []
                for item in items:
                    if item.external_id not in seen and filters.in_budget(item.price):
                        products.append(item)
                        seen.add(item.external_id)
                        if len(products) == filters.limit:
                            break
                results[query] = products
            except ProviderError as exc:
                results[query] = exc
                if exc.code in ("rate_limited", "access_denied", "redirect_rejected"):
                    stopped = exc.code
            except timeout_error:
                results[query] = ProviderError("timeout")
            except browser_error:
                results[query] = ProviderError("network_error")
        return results

    def read_page(self, page, url):
        response = page.goto(url, wait_until="domcontentloaded")
        if response is None:
            raise ProviderError("invalid_response")
        if response.status == 429:
            raise ProviderError("rate_limited")
        if response.status in (401, 403, 498):
            raise ProviderError("access_denied")
        if not response.ok:
            raise ProviderError("upstream_error")
        target = urlsplit(url)
        if urlsplit(page.url)[:2] != target[:2]:
            raise ProviderError("redirect_rejected")
        # Use the same DOM extractor as the saved-page preview. Never click challenges.
        script = SCRIPT.read_text(encoding="utf-8")
        result = page.wait_for_function(
            "shop => {" + script + r"""
            if (/captcha|antibot|доступ ограничен|подтвердите, что вы не робот/i.test(document.title)
                || document.querySelector('iframe[src*="captcha"],form[action*="captcha"]'))
                return {error:'access_denied'}
            const items=marketplaceCards(document,shop)
            if(items.length)return {items}
            if(document.querySelector('[data-marker="search-results/empty"],[data-widget="searchResultsEmpty"]'))
                return {items:[]}
            return false
            }""", arg=self.shop, polling=300,
        ).json_value()
        if urlsplit(page.url)[:2] != target[:2]:
            raise ProviderError("redirect_rejected")
        if result.get("error"):
            raise ProviderError(result["error"])
        return result["items"]
