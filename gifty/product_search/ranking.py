"""Local ranking on seller-supplied titles and attributes. No network calls."""
import re
from datetime import timedelta
from urllib.parse import urlencode


# At most two variations, always retaining the original product and qualifiers.
VARIANTS = {
    "кошелек": ("ручной работы", "от мастера"),
    "свеча": ("авторская", "ручной работы"),
    "браслет": ("именной", "ручной работы"),
    "кружка": ("ручной работы", "с росписью"),
    "картина": ("авторская", "на заказ"),
    "шкатулка": ("с гравировкой", "ручной работы"),
    "портрет": ("на заказ", "от художника"),
    "ежедневник": ("именной", "с гравировкой"),
}
CITIES = {
    "москва": "moskva", "санкт-петербург": "sankt-peterburg", "казань": "kazan",
    "екатеринбург": "ekaterinburg", "новосибирск": "novosibirsk", "самара": "samara",
    "краснодар": "krasnodar", "нижний новгород": "nizhniy_novgorod",
    "ростов-на-дону": "rostov-na-donu", "пермь": "perm", "уфа": "ufa",
}
UNRELATED = re.compile(
    r"\b(куплю|купим|покупаю|покупка|скуп\w*|выкуп\w*|ищу|ремонт\w*|почин\w*|аренд\w*|"
    r"прокат\w*|сдам|сниму|обменяю|ваканси\w*|требуется|продано|продан[аы]?|"
    r"запчаст\w*|чехол для|форма для|набор для изготовления)\b"
)


def normalize(value):
    return " ".join(value.casefold().replace("ё", "е").split())


def words(value):
    return set(re.findall(r"[^\W_]+", normalize(value)))


def expand_query(query):
    terms = words(query)
    variants = [query]
    if "свеча" in terms and terms & {"зажигания", "накала"}:
        return variants
    for name, additions in VARIANTS.items():
        if name in terms:
            for extra in additions:
                phrase = f"{query} {extra}"
                if not words(extra) <= terms and len(phrase) <= 200:
                    variants.append(phrase)
            break
    return variants


def search_links(query, filters):
    city = filters.city or ""
    slug = CITIES.get(normalize(city))
    params = {}
    if filters.budget_min is not None:
        params["pmin"] = filters.budget_min
    if filters.budget_max is not None:
        params["pmax"] = filters.budget_max
    links = []
    for phrase in expand_query(query):
        params["q"] = phrase if slug or not city else f"{phrase} {city}"
        links.append({"query": phrase, "url": f"https://www.avito.ru/{slug or 'rossiya'}?{urlencode(params)}"})
    return links


def match_terms(value):
    terms = words(value) - {"и", "с", "в", "для", "на", "из", "от"}
    for material, adjective in (("кожи", "кожаный"), ("дерева", "деревянная"), ("керамики", "керамическая")):
        if material in terms:
            terms.add(adjective)
    return terms


def relevance(product, phrases, filters, updated, now):
    if not filters.in_budget(product.price):
        return None
    if filters.city and normalize(product.city or "") != normalize(filters.city):
        return None
    title = normalize(product.title)
    terms = match_terms(title)
    required = match_terms(phrases[0])
    if product.is_handmade is True:
        terms.update(("ручной", "работы"))
    if product.is_handmade is False and "ручной" in required:
        return None
    if not required or not required <= terms or UNRELATED.search(title):
        return None
    if re.search(r"\b(не|без)\s+(ручн\w*|гравиров\w*|роспис\w*)", title):
        if required & {"ручной", "гравировкой", "росписью"}:
            return None
    score = 45 + 10 * (normalize(phrases[0]) in title)
    score += 6 * any(match_terms(phrase) <= terms for phrase in phrases[1:])
    score += 10 * (product.is_handmade is True)
    score += 8 * (product.is_personalizable is True)
    score += 6 * (product.condition == "new")
    score += 5 * bool(product.image_url)
    score += round(product.seller_rating or 0)
    if updated and timedelta(0) <= now - updated <= timedelta(days=14):
        score += 5
    return score
