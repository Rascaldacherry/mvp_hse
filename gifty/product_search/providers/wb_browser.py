from dataclasses import replace
from threading import BoundedSemaphore
from urllib.parse import parse_qs, urlencode, urlsplit

from ..contracts import ProductResult, ProviderError
from ..transport import MAX_RESPONSE_BYTES
from .common import collect_products, identifier, product_image, rubles_to_minor, text
from .wb import WildberriesProvider


SEARCH_PAGE = "https://www.wildberries.ru/catalog/0/search.aspx"
_browser_slot = BoundedSemaphore(1)


def matches_search(url, query):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in {
        "www.wildberries.ru", "wildberries.ru", "search.wb.ru",
    }:
        return False
    if not parts.path.endswith("/search"):
        return False
    params = parse_qs(parts.query)
    phrase = params.get("query", [""])[0]
    return (" ".join(phrase.split()).casefold() == query.casefold()
            and params.get("page", ["1"]) == ["1"]
            and params.get("curr", ["rub"])[0].lower() == "rub")


def check_status(status):
    if status in {401, 403, 498}:
        raise ProviderError("access_denied")
    if status == 429:
        raise ProviderError("rate_limited")
    if not 200 <= status < 300:
        raise ProviderError("upstream_error")


class BrowserWildberriesProvider:
    """Local desktop mode. Read the search response loaded by an isolated Chrome tab."""

    def __init__(self, timeout, window="minimized"):
        if window not in ("minimized", "headless", "visible"):
            raise RuntimeError("WB_BROWSER_WINDOW must be minimized, headless or visible.")
        self.window = window
        self.timeout_ms = max(1, int(timeout * 1000))

    def open_tab(self, browser):
        page = browser.new_page(locale="ru-RU")
        page.set_default_timeout(self.timeout_ms)
        if self.window == "minimized":
            # Chrome can ignore --start-minimized. Only control this temporary page's window.
            session = page.context.new_cdp_session(page)
            try:
                window = session.send("Browser.getWindowForTarget")
                if window["bounds"]["windowState"] != "minimized":
                    session.send("Browser.setWindowBounds", {
                        "windowId": window["windowId"], "bounds": {"windowState": "minimized"},
                    })
            finally:
                session.detach()
        return page

    def search(self, query, limit):
        try:
            from playwright.sync_api import Error, TimeoutError, sync_playwright
        except ImportError:
            raise ProviderError("browser_unavailable") from None

        with _browser_slot:
            try:
                with sync_playwright() as pw:
                    with pw.chromium.launch(
                        channel="chrome", headless=self.window == "headless", timeout=self.timeout_ms,
                        args=["--start-minimized"] if self.window == "minimized" else [],
                    ) as browser:
                        page = self.open_tab(browser)
                        products = self.read_page(page, query, limit, TimeoutError)
                        try:
                            return attach_photos(page, products, min(2500, max(1, self.timeout_ms)), TimeoutError)
                        except Error:
                            # The search succeeded even if the tab closed before the photos appeared.
                            return products
            except TimeoutError:
                raise ProviderError("timeout") from None
            except Error:
                raise ProviderError("browser_unavailable") from None

    @staticmethod
    def read_page(page, query, limit, timeout_error=TimeoutError):
        responses = []

        def capture(response):
            if matches_search(response.url, query):
                responses.append(response)

        page.on("response", capture)
        document = page.goto(SEARCH_PAGE + "?" + urlencode({"search": query}),
                             wait_until="commit")
        if document is None:
            raise ProviderError("invalid_response")
        if document.status == 498:
            # Allow one site-initiated reload. Never submit the search again ourselves.
            try:
                document = page.wait_for_event(
                    "response", predicate=lambda r: r.request.is_navigation_request()
                    and r.frame == page.main_frame and r.url.startswith(SEARCH_PAGE),
                    timeout=75000,
                )
            except timeout_error:
                raise ProviderError("access_denied") from None
        check_status(document.status)
        try:
            response = responses[0] if responses else page.wait_for_event(
                "response", predicate=lambda r: matches_search(r.url, query),
            )
        except timeout_error:
            return read_visible_cards(page, query, limit)
        check_status(response.status)
        if len(response.body()) > MAX_RESPONSE_BYTES:
            raise ProviderError("response_too_large")
        try:
            data = response.json()
            return WildberriesProvider.parse_results(data, limit)
        except (ValueError, ProviderError):
            return read_visible_cards(page, query, limit)


CARD_PHOTOS = r"""({ids, partial}) => {
    const photos = {};
    for (const card of document.querySelectorAll('main article')) {
        const path = card.querySelector('a[href*="/detail.aspx"]')?.pathname;
        const id = path?.match(/^\/catalog\/(\d+)\/detail\.aspx$/)?.[1];
        if (!ids.includes(id)) continue;
        const img = card.querySelector('img.j-thumbnail') || card.querySelector('img');
        const src = [img?.currentSrc, img?.src, img?.dataset.src].find(
            url => url?.includes('/' + id + '/images/')
        );
        if (src) photos[id] = src;
    }
    return partial || ids.every(id => photos[id]) ? photos : false;
}"""


def attach_photos(page, products, timeout_ms, timeout_error=TimeoutError):
    ids = [p.external_id for p in products if not p.image_url]
    if not ids:
        return products
    try:
        photos = page.wait_for_function(CARD_PHOTOS, arg={"ids": ids}, timeout=timeout_ms).json_value()
    except timeout_error:
        photos = page.evaluate(CARD_PHOTOS, {"ids": ids, "partial": True})
    return [
        replace(p, image_url=product_image("wb", {"image": photos[p.external_id]}))
        if p.external_id in photos else p for p in products
    ]


def read_visible_cards(page, query, limit):
    heading = page.locator("main h1").first
    if not heading.count() or " ".join(heading.inner_text().split()).casefold() != query.casefold():
        raise ProviderError("invalid_response")
    cards = page.locator("main article:visible").evaluate_all(r"""articles => articles.map(a => ({
        id: a.querySelector('a[href*="/detail.aspx"]')?.pathname.match(/^\/catalog\/(\d+)\/detail\.aspx$/)?.[1],
        title: a.querySelector('h2')?.innerText,
        price: a.querySelector('ins')?.innerText,
        wallet: /с\s+WB\s+Кошельком/i.test(a.innerText)
    }))""")
    if not cards:
        raise ProviderError("invalid_response")
    return collect_products(cards, parse_visible_card, limit)


def parse_visible_card(card):
    article = identifier(card.get("id"))
    title = " ".join(text(card.get("title")).split())
    price = rubles_to_minor(card.get("price"))
    if not article or not title or not price or "₽" not in card["price"]:
        return None
    return ProductResult(
        marketplace="wb", external_id=article, title=title, price=price,
        url=f"https://www.wildberries.ru/catalog/{article}/detail.aspx",
        price_condition="wb_wallet" if card.get("wallet") else None,
    )
