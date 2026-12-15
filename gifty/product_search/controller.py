from flask import Blueprint, current_app, jsonify, request
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge

from .contracts import InvalidSearch, ProviderError, parse_search
from .providers.avito import SavedAvitoPage
from .providers.ozon import SavedOzonPage
from .service import ProductSearchService


product_search = Blueprint("product_search", __name__, url_prefix="/api/v1/products")
page_preview = Blueprint("page_preview", __name__)


@product_search.post("/search")
def search_products():
    if not request.is_json:
        return jsonify(error={"code": "unsupported_media_type", "message": "Используй Content-Type: application/json."}), 415
    request.max_content_length = 16 * 1024
    service = current_app.extensions["product_search"]
    try:
        search_input = parse_search(request.get_json(), current_app.config["PRODUCT_SEARCH_LIMIT"],
                                    available_marketplaces=service.providers)
    except RequestEntityTooLarge:
        return jsonify(error={"code": "payload_too_large", "message": "Максимальный размер запроса — 16 КБ."}), 413
    except (BadRequest, InvalidSearch) as exc:
        message = str(exc) if isinstance(exc, InvalidSearch) else "Некорректный JSON."
        return jsonify(error={"code": "invalid_request", "message": message}), 400
    result = service.search(search_input)
    return jsonify(result), 502 if result["status"] == "error" else 200


@page_preview.post("/api/v1/products/<any(avito,ozon):shop>/preview")
def preview_page(shop):
    request.max_content_length = 256 * 1024
    try:
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or not isinstance(body.get("search"), dict):
            raise InvalidSearch("Не удалось прочитать параметры поиска.")
        rows = body.get("items")
        if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
            raise InvalidSearch("Нужно от 1 до 100 карточек.")
        filters = parse_search({**body["search"], "marketplaces": [shop]},
                               current_app.config["PRODUCT_SEARCH_LIMIT"])
        provider = SavedAvitoPage(rows) if shop == "avito" else SavedOzonPage(rows)
    except ProviderError:
        return jsonify(error="Не удалось распознать карточки."), 422
    except RequestEntityTooLarge:
        return jsonify(error="Слишком много данных для предпросмотра."), 413
    except InvalidSearch as exc:
        return jsonify(error=str(exc)), 400
    service = ProductSearchService({shop: provider})
    result = service.search(filters)
    return jsonify(result), 422 if result["status"] == "error" else 200
