import re

from ..product_search.contracts import InvalidSearch, MAX_QUERIES, parse_search


MAX_ATTEMPTS = 3
MAX_PICKS = 3
MAX_CANDIDATES = 16
QUESTIONS = {
    "recipient": "Кому вы выбираете подарок и насколько вы близки?",
    "interests": "Чем человек увлекается или как любит проводить свободное время?",
    "budget": "На какую сумму в рублях вы рассчитываете? Можно указать верхнюю границу или диапазон.",
    "occasion": "По какому поводу дарите подарок?",
    "age": "Сколько лет получателю? Достаточно примерного возраста.",
    "routine": "Что обычно радует человека в повседневной жизни?",
    "experience": "Человек только пробует это занятие или уже увлекается им всерьёз?",
    "avoid": "Что у человека уже есть и какие подарки точно стоит исключить?",
    "style": "Какой подарок будет ближе по характеру — практичный, душевный или с юмором?",
    "constraints": "Какие характеристики для вас обязательны при выборе?",
    "currency": "Какой бюджет заложить в рублях? Площадки показывают рублёвые цены.",
    "marketplace": "Выбранная площадка сейчас не подключена. Проверить доступные магазины?",
}


def object_schema(properties):
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}


def function(name, description, properties):
    return {"name": name, "description": description,
            "parameters": object_schema(properties), "strict": True}


def search_tool(marketplaces):
    return function("search_products", "Ищи несколько идей и синонимы одним запросом. Цены в копейках.", {
        "queries": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": MAX_QUERIES},
        "marketplaces": {"type": "array", "items": {"type": "string", "enum": list(marketplaces)},
                         "minItems": 1, "maxItems": len(marketplaces)},
        "budget_min": {"type": ["integer", "null"], "description": "Нижняя граница в копейках или null."},
        "budget_max": {"type": ["integer", "null"], "description": "Потолок в копейках, null при отсутствии лимита."},
        "characteristics": {
            "type": "array", "items": {"type": "string"}, "maxItems": 8,
            "description": "Обычно []. Только если явно требуется точное слово в названии или бренде.",
        },
    })


def question_tool(history, profile):
    asked = {entry["content"] for entry in history if entry["role"] == "assistant"}
    details = " ".join(entry["content"] for entry in history if entry["role"] == "user").casefold()
    rubles = re.search(r"\d\s*(?:₽|руб|тыс)", details)
    foreign_currency = re.search(r"[$€]|\b(?:usd|eur|доллар\w*|евро)\b", details)
    known = {
        "recipient": profile.get("relationship_type"),
        "age": profile.get("age_category") or profile.get("age") is not None
               or re.search(r"\d\s*(?:лет|год|года)\b", details),
        "interests": profile.get("interests"),
        "budget": rubles or foreign_currency or profile.get("preferred_budget_max") is not None,
        "currency": rubles or (not foreign_currency and profile.get("preferred_budget_currency", "RUB") == "RUB"),
    }
    topics = [key for key, question in QUESTIONS.items() if not known.get(key) and question not in asked]
    if topics:
        return function("ask_question", "Выбери одно действительно нужное уточнение.", {
            "topic": {"type": "string", "enum": topics},
        })


def selection_tool(products):
    return function("select_products", "Расположи подходящие варианты по убыванию уместности.", {
        "items": {
            "type": "array", "maxItems": MAX_PICKS,
            "items": object_schema({
                "id": {"type": "string", "enum": list(products)},
                "reason": {"type": "string", "maxLength": 180, "description": "Краткий личный сценарий использования."},
            }),
        },
    })


def normalized(value):
    return " ".join(value.casefold().replace("ё", "е").split())


def matches(product, minimum, maximum, characteristics):
    price = product["price"]
    if product["currency"] != "RUB" or type(price) is not int or price <= 0:
        return False
    if (minimum is not None and price < minimum) or (maximum is not None and price > maximum):
        return False
    title = normalized(product["title"] + " " + (product.get("brand") or ""))
    return all(re.search(rf"(?<!\w){re.escape(term)}(?!\w)", title) for term in characteristics)


class ProductSearchTool:
    """One user turn. Only this registry can supply facts for the final cards."""

    def __init__(self, service, limit):
        self.service = service
        self.limit = limit
        self.attempts = 0
        self.products = {}
        self.references = {}
        self.failed = set()
        self.queries = set()
        self.constraints = None
        self.has_response = False

    def search_products(self, *, queries, marketplaces, budget_min, budget_max, characteristics):
        search = parse_search({"queries": queries, "marketplaces": marketplaces}, self.limit,
                              available_marketplaces=self.service.providers)
        if any(re.search(r"@|://|www\.|(?:\d[ ()+-]*){10}", query, re.IGNORECASE) for query in search.queries):
            raise InvalidSearch("Используй только названия товаров без контактов, ссылок и длинных номеров.")
        if any(value is not None and (type(value) is not int or value < 0)
               for value in (budget_min, budget_max)):
            raise InvalidSearch("Бюджет задаётся целыми неотрицательными копейками или null.")
        if budget_min is not None and budget_max is not None and budget_min > budget_max:
            raise InvalidSearch("Проверь границы бюджета.")
        if (not isinstance(characteristics, list) or len(characteristics) > 8
                or any(not isinstance(term, str) or not term.strip() or len(term) > 80 for term in characteristics)):
            raise InvalidSearch("Передай до восьми обязательных характеристик длиной до 80 символов.")
        terms = frozenset(normalized(term) for term in characteristics)
        constraints = (budget_min, budget_max, terms, frozenset(search.marketplaces))
        if self.constraints is not None and self.constraints != constraints:
            raise InvalidSearch("Сохрани бюджет, обязательные характеристики и площадки первого поиска.")
        phrases = {normalized(query) for query in search.queries}
        if self.queries & phrases:
            raise InvalidSearch("Переформулируй запросы. Используй только новые фразы.")
        if self.attempts >= MAX_ATTEMPTS:
            raise InvalidSearch("Попытки исчерпаны.")
        self.constraints = constraints
        self.queries.update(phrases)
        self.attempts += 1
        response = self.service.search(search)
        output = {"status": response["status"], "attempts_left": MAX_ATTEMPTS - self.attempts,
                  "results": [], "products": {}}
        groups = []
        for row in response["results"]:
            sources = {}
            output["results"].append({"query": row["query"], "marketplaces": sources})
            for name, result in row["marketplaces"].items():
                sources[name] = {"status": result["status"], "ids": []}
                if result["status"] == "error":
                    self.failed.add(name)
                    continue
                self.has_response = True
                groups.append((sources[name]["ids"], [
                    product for product in result["products"]
                    if matches(product, budget_min, budget_max, terms)
                ]))
        # Take one rank at a time so later ideas and shops also fit in the local context.
        for rank in range(search.limit):
            for ids, products in groups:
                if rank >= len(products):
                    continue
                product = products[rank]
                identity = (product["marketplace"], product["external_id"])
                if identity not in self.references:
                    if len(output["products"]) >= MAX_CANDIDATES:
                        continue
                    key = f"p{len(self.references) + 1}"
                    self.references[identity] = key
                    self.products[key] = product
                    output["products"][key] = {
                        field: product[field] for field in ("brand", "price", "price_condition", "rating", "reviews_count")
                        if product.get(field) is not None
                    }
                    output["products"][key]["title"] = product["title"][:200]
                if self.references[identity] in self.products:
                    ids.append(self.references[identity])
        return output
