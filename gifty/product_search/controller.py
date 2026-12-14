from flask import Blueprint, current_app, jsonify, request
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge

from .contracts import InvalidSearch, parse_search


product_search = Blueprint("product_search", __name__, url_prefix="/api/v1/products")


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
