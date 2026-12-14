from dataclasses import asdict, dataclass


MARKETPLACES = ("wb", "ozon")
MAX_LIMIT = 20
MAX_QUERIES = 10


class InvalidSearch(ValueError):
    pass


class ProviderError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class SearchInput:
    queries: tuple[str, ...]
    marketplaces: tuple[str, ...]
    limit: int


@dataclass(frozen=True)
class ProductResult:
    marketplace: str
    external_id: str
    title: str
    url: str
    price: int
    currency: str = "RUB"
    original_price: int | None = None
    brand: str | None = None
    image_url: str | None = None
    rating: float | None = None
    reviews_count: int | None = None
    price_condition: str | None = None

    def to_dict(self):
        fields = asdict(self)
        if self.price_condition is None:
            fields.pop("price_condition")
        return fields


def parse_search(payload, default_limit, *, available_marketplaces=MARKETPLACES):
    if not isinstance(payload, dict):
        raise InvalidSearch("Ожидается JSON-объект.")
    if payload.keys() - {"queries", "marketplaces", "limit"}:
        raise InvalidSearch("Допустимые поля: queries, marketplaces, limit.")
    queries = payload.get("queries")
    if not isinstance(queries, list) or not 1 <= len(queries) <= MAX_QUERIES:
        raise InvalidSearch(f"queries: от 1 до {MAX_QUERIES} поисковых фраз.")
    normalized = []
    for query in queries:
        if not isinstance(query, str) or not query.strip() or len(query) > 200:
            raise InvalidSearch("Каждая поисковая фраза — непустая строка длиной до 200 символов.")
        query = " ".join(query.split())
        if query not in normalized:
            normalized.append(query)
    limit = payload.get("limit", default_limit)
    if type(limit) is not int or not 1 <= limit <= MAX_LIMIT:
        raise InvalidSearch(f"limit: целое число от 1 до {MAX_LIMIT} для каждой площадки.")
    marketplaces = payload.get("marketplaces", list(MARKETPLACES))
    if (not isinstance(marketplaces, list) or not marketplaces
            or any(not isinstance(item, str) or item not in available_marketplaces for item in marketplaces)
            or len(set(marketplaces)) != len(marketplaces)):
        raise InvalidSearch(f"marketplaces: выберите из {', '.join(available_marketplaces)} без повторений.")
    return SearchInput(tuple(normalized), tuple(marketplaces), limit)
