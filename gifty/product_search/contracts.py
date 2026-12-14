from dataclasses import asdict, dataclass


DEFAULT_MARKETPLACES = ("wb", "ozon")
MARKETPLACES = (*DEFAULT_MARKETPLACES, "avito")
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
    city: str | None = None
    budget_min: int | None = None
    budget_max: int | None = None

    def in_budget(self, price):
        return ((self.budget_min is None or price >= self.budget_min * 100)
                and (self.budget_max is None or price <= self.budget_max * 100))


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
    if payload.keys() - {"queries", "marketplaces", "limit", "city", "budget_min", "budget_max"}:
        raise InvalidSearch("Допустимые поля: queries, marketplaces, limit, city, budget_min, budget_max.")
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
    city, low, high = parse_filters(payload)
    defaults = MARKETPLACES if city or low is not None or high is not None else DEFAULT_MARKETPLACES
    marketplaces = payload.get("marketplaces", list(defaults))
    if (not isinstance(marketplaces, list) or not marketplaces
            or any(not isinstance(item, str) or item not in available_marketplaces for item in marketplaces)
            or len(set(marketplaces)) != len(marketplaces)):
        raise InvalidSearch(f"marketplaces: выберите из {', '.join(available_marketplaces)} без повторений.")
    return SearchInput(tuple(normalized), tuple(marketplaces), limit, city, low, high)


def parse_filters(payload):
    city = payload.get("city")
    if "city" in payload:
        if (not isinstance(city, str) or not city.strip() or len(city) > 80
                or not any(c.isalpha() for c in city)
                or any(not c.isalnum() and c not in " .-'’" for c in city)):
            raise InvalidSearch("city: название города до 80 символов.")
        city = " ".join(city.split())
    low, high = payload.get("budget_min"), payload.get("budget_max")
    for key in ("budget_min", "budget_max"):
        if key in payload and (type(payload[key]) is not int or not 0 <= payload[key] <= 1_000_000_000):
            raise InvalidSearch(f"{key}: целое число рублей от 0 до 1 000 000 000.")
    if low is not None and high is not None and low > high:
        raise InvalidSearch("budget_min не может превышать budget_max.")
    return city, low, high
