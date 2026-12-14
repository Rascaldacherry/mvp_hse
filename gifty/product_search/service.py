from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import logging
from urllib.parse import urlencode

from .contracts import ProviderError
from .providers.ozon import ozon_search_url
from .providers.wb_browser import SEARCH_PAGE
from .ranking import search_links


logger = logging.getLogger(__name__)
ERROR_MESSAGES = {
    "avito_not_configured": "Карточки Авито пока недоступны. Можно открыть поиск по ссылкам ниже.",
    "avito_feed_unavailable": "Не удалось открыть каталог Авито.",
    "browser_unavailable": "Ошибка Chrome. Проверьте установку Chrome и requirements-wb.txt.",
    "bhapi_access_denied": "BHAPI отклонил запрос. Проверьте токен и доступ к поиску WB.",
    "yandex_access_denied": "BHAPI отклонил запрос к Яндекс Маркету.",
    "access_denied": "Маркетплейс отклонил запрос; возможна антибот-защита.",
    "rate_limited": "Маркетплейс ограничил частоту запросов.",
    "timeout": "Маркетплейс не ответил за отведённое время.",
    "network_error": "Не удалось подключиться к маркетплейсу.",
    "redirect_rejected": "Маркетплейс перенаправил запрос вместо выдачи данных.",
    "invalid_response": "Не распознан ответ: возможна блокировка или изменение формата.",
    "response_too_large": "Ответ маркетплейса превысил допустимый размер.",
    "upstream_error": "Ошибка ответа маркетплейса.",
    "internal_error": "Внутренняя ошибка адаптера маркетплейса.",
}


class ProductSearchService:
    def __init__(self, providers):
        self.providers = providers

    def search(self, search_input):
        tasks = [(query, name) for query in search_input.queries for name in search_input.marketplaces]
        # Bounded parallelism; providers never access Flask globals or DB sessions.
        with ThreadPoolExecutor(max_workers=4) as executor:
            batches = {
                name: executor.submit(self.providers[name].search_batch, search_input)
                for name in search_input.marketplaces if hasattr(self.providers[name], "search_batch")
            }
            futures = {task: executor.submit(self._search_one, *task, search_input)
                       for task in tasks if task[1] not in batches}
            results = [{
                "query": query,
                "marketplaces": {
                    name: (self._search_one(query, name, search_input, batches[name]) if name in batches
                           else futures[(query, name)].result())
                    for name in search_input.marketplaces
                },
            } for query in search_input.queries]
        statuses = [value["status"] for result in results for value in result["marketplaces"].values()]
        errors = statuses.count("error")
        status = "error" if errors == len(statuses) else "partial" if errors else "ok"
        return {"status": status, "limit_per_marketplace": search_input.limit, "results": results}

    def _search_one(self, query, marketplace, filters, batch=None):
        error = None
        products = []
        try:
            if batch is not None:
                items = batch.result()[query]
                if isinstance(items, ProviderError):
                    raise items
                products = items
            else:
                items = self.providers[marketplace].search(query, filters.limit)
                products = [item for item in items if filters.in_budget(item.price)][:filters.limit]
        except ProviderError as exc:
            error = {"code": exc.code, "message": ERROR_MESSAGES.get(exc.code, ERROR_MESSAGES["upstream_error"])}
        except Exception:
            # Do not log request URLs, cookies, query text or raw provider exceptions.
            logger.error("product_search_adapter_error marketplace=%s", marketplace)
            error = {"code": "internal_error", "message": ERROR_MESSAGES["internal_error"]}
        result = {
            "status": "error" if error else "ok" if products else "empty",
            "count": len(products), "products": [product.to_dict() for product in products],
            "checked_at": datetime.now(timezone.utc).isoformat(), "error": error,
        }
        if marketplace == "avito":
            result["search_links"] = search_links(query, filters)
        elif marketplace == "ozon" and not products:
            result["search_links"] = [{"query": query, "url": ozon_search_url(query)}]
        elif marketplace == "wb" and not products:
            result["search_links"] = [{"query": query, "url": SEARCH_PAGE + "?" + urlencode({"search": query})}]
        return result
