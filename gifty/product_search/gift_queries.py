"""Development integration for the prototype. The ML team supplies a callable."""
import os
import re

from flask import Blueprint, current_app, jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge

from .contracts import InvalidSearch, parse_filters, parse_search
from .ranking import normalize


gift_queries = Blueprint("gift_queries", __name__)

# Only fixed product phrases leave the local keyword matcher.
KEYWORDS = (
    (r"кошел|портмоне", "кожаный кошелек"),
    (r"круж[кеч]|чашк|керамик|гончар", "керамическая кружка"),
    (r"свеч|аромат", "ароматическая свеча"),
    (r"браслет|украшени", "браслет ручной работы"),
    (r"шкатул", "деревянная шкатулка"),
    (r"книг|читат", "книга"),
    (r"кофе", "набор для кофе"),
    (r"рисов|скетч|худож", "скетчбук"),
    (r"музык|наушник", "наушники"),
    (r"картин|живопис", "картина"),
    (r"фото|портрет", "портрет"),
    (r"спорт|трениров", "бутылка для тренировок"),
)
INTERESTS = {
    "Для души": ["ароматическая свеча", "керамическая кружка"],
    "Полезное": ["кожаный кошелек", "деревянная шкатулка"],
    "ЗОЖ": ["бутылка для тренировок", "коврик для йоги"],
    "Геймеру": ["коврик для мыши", "игровые наушники"],
    "Необычное": ["браслет ручной работы", "деревянная шкатулка"],
    "Официальное": ["кожаный ежедневник", "ручка"],
    "Забавное": ["кружка с принтом", "настольная игра"],
    "Хобби": ["скетчбук", "набор для рисования"],
    "Техника": ["портативная колонка", "наушники"],
}


def local_queries(profile):
    prompt = normalize(profile.get("prompt", ""))
    age = profile.get("age", 18)
    if profile.get("age_unit") == "months" or age < 3:
        return ["мягкая книжка", "детский плед"]
    matches = [phrase for pattern, phrase in KEYWORDS if re.search(pattern, prompt)]
    if not matches and (age < 12 or re.search(r"ребен|малыш|детск", prompt)):
        return ["детская книга", "набор для рисования"]
    return matches or INTERESTS.get(profile.get("interest"), INTERESTS["Для души"])


RELATED = {
    "керамическая кружка": ["чайная пара", "керамическая пиала", "заварочный чайник", "набор для лепки"],
    "набор для кофе": ["кофемолка", "кофе в зернах", "турка для кофе", "термокружка"],
    "книга": ["закладка для книг", "лампа для чтения", "обложка для книги", "книжная подставка"],
    "скетчбук": ["набор для рисования", "акварельные краски", "набор кистей", "пенал для художника"],
    "наушники": ["портативная колонка", "подставка для наушников", "виниловая пластинка", "музыкальная шкатулка"],
    "кожаный кошелек": ["кожаная ключница", "картхолдер", "обложка для паспорта", "кожаный ежедневник"],
    "ароматическая свеча": ["диффузор для дома", "подсвечник", "керамическая кружка", "плед"],
    "браслет ручной работы": ["деревянная шкатулка", "именной кулон", "серебряная цепочка", "подставка для украшений"],
    "деревянная шкатулка": ["шкатулка с гравировкой", "органайзер для украшений", "деревянная ключница", "резная рамка"],
    "картина": ["набор для живописи", "картина по номерам", "постер", "рамка для картины"],
    "портрет": ["фотоальбом", "фоторамка", "фотокнига", "моментальный фотоаппарат"],
    "бутылка для тренировок": ["коврик для йоги", "спортивная сумка", "фитнес резинки", "спортивное полотенце"],
    "коврик для мыши": ["игровые наушники", "игровая мышь", "механическая клавиатура", "геймпад"],
    "кожаный ежедневник": ["ручка", "визитница", "настольный органайзер", "папка для документов"],
    "кружка с принтом": ["настольная игра", "забавные носки", "пазл", "подушка с принтом"],
    "портативная колонка": ["наушники", "внешний аккумулятор", "беспроводная зарядка", "умная лампа"],
    "мягкая книжка": ["детский плед", "погремушка", "мягкие кубики", "развивающий коврик"],
    "детская книга": ["набор для рисования", "детский пазл", "настольная игра для детей", "раскраска"],
}


def related_queries(profile):
    primary = local_queries(profile)
    phrases = dict.fromkeys([*primary, *RELATED.get(primary[0], [])])
    return {"queries": list(phrases)[:profile.get("idea_limit", 2)]}


def stub_model(profile):
    """Keep the model contract, independent of the supplied profile."""
    return {"queries": ["керамическая кружка"]}


@gift_queries.post("/api/v1/gifts/queries")
def suggest():
    request.max_content_length = 16 * 1024
    try:
        profile = request.get_json(silent=True)
    except RequestEntityTooLarge:
        return jsonify(error="Слишком большой запрос."), 413
    fields = {"prompt", "recipient", "age", "age_unit", "occasion", "interest", "city",
              "budget_min", "budget_max", "idea_limit", "delivery"}
    if not isinstance(profile, dict) or profile.keys() - fields:
        return jsonify(error="Проверьте поля анкеты."), 400
    for key in ("prompt", "recipient", "occasion", "interest", "delivery"):
        if key in profile and (not isinstance(profile[key], str) or not 1 <= len(profile[key].strip()) <= 400):
            return jsonify(error="Проверьте описание получателя."), 400
    count = profile.get("idea_limit", 2)
    age = profile.get("age", 18)
    if (not (profile.get("prompt") or profile.get("interest"))
            or type(count) is not int or count not in (2, 5)
            or type(age) is not int or not 0 <= age <= 120
            or profile.get("age_unit", "years") not in ("months", "years")):
        return jsonify(error="Проверьте возраст, интересы и число идей."), 400
    filters = {k: profile[k] for k in ("city", "budget_min", "budget_max") if k in profile}
    limit = current_app.config["PRODUCT_SEARCH_LIMIT"]
    try:
        parse_filters(filters)
    except InvalidSearch as exc:
        return jsonify(error=str(exc)), 400

    model = current_app.config.get("GIFT_QUERY_MODEL")
    mode = current_app.config.get("GIFT_QUERY_MODE", os.getenv("GIFT_QUERY_MODE", "stub"))
    try:
        if model is not None:
            source, answer = "ml", model(dict(profile))
            if isinstance(answer, list):
                answer = {"queries": answer}
        elif mode == "keywords":
            source, answer = "keywords", {"queries": local_queries(profile)[:count]}
        elif mode == "related":
            source, answer = "keywords", related_queries(profile)
        else:
            source, answer = "stub", stub_model(profile)
        # Never pass the profile or arbitrary model output to marketplace adapters.
        result = {k: answer[k] for k in ("queries", "city", "budget_min", "budget_max", "limit") if k in answer}
        result.update(filters)
        search = parse_search(result, limit)
    except Exception:
        return jsonify(error="Не удалось получить поисковые фразы от модели."), 502
    return jsonify(source=source, search={
        **result, "queries": search.queries, "limit": search.limit,
    })
