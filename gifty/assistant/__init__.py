import os
from secrets import token_hex

from .controller import assistant
from .model import LocalModel


def init_app(app):
    if not app.secret_key:
        app.secret_key = os.getenv("SECRET_KEY")
    if not app.secret_key and (app.testing or app.config["APP_ENV"] == "development"):
        app.secret_key = token_hex(32)
    app.config.setdefault("ASSISTANT_MODEL", os.getenv("ASSISTANT_MODEL", "qwen3-4b"))
    app.config.setdefault("ASSISTANT_PORT", os.getenv("ASSISTANT_PORT", "8137"))
    try:
        port = int(app.config["ASSISTANT_PORT"])
        if not 1 <= port <= 65535:
            raise ValueError
    except (ValueError, TypeError):
        raise RuntimeError("ASSISTANT_PORT must be 1..65535.") from None
    app.extensions["assistant_model"] = LocalModel(port, app.config["ASSISTANT_MODEL"])
    app.register_blueprint(assistant)
