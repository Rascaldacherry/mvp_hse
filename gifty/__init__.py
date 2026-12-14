import os

from flask import Blueprint, Flask
from sqlalchemy.engine import make_url

from .extensions import db, migrate


def create_app(config=None, *, instance_path=None):
    app = Flask(__name__, instance_path=instance_path)
    app.config.from_mapping(
        APP_ENV=os.getenv("APP_ENV", "production"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL"),
    )
    if config is not None:
        app.config.update(config)

    database_uri = app.config["SQLALCHEMY_DATABASE_URI"]
    if not database_uri and (app.config["APP_ENV"] == "development" or app.testing):
        database_uri = "sqlite:///gifty.sqlite3"
    if not database_uri:
        raise RuntimeError("Set DATABASE_URL before starting Gifty AI.")

    url = make_url(database_uri)
    if url.drivername in {"postgres", "postgresql"}:
        url = url.set(drivername="postgresql+psycopg")
    app.config["SQLALCHEMY_DATABASE_URI"] = url

    # Import the whole metadata before Alembic compares it with the database.
    from . import models  # noqa: F401
    from .assistant import init_app as init_assistant
    from .preview import preview
    from .demo_shop import accounts
    from .seed import seed_demo
    from .product_search import init_app as init_product_search

    db.init_app(app)
    migrate.init_app(app, db, render_as_batch=url.get_backend_name() == "sqlite")
    app.cli.add_command(seed_demo)
    app.register_blueprint(preview)
    app.register_blueprint(accounts)
    init_product_search(app)
    init_assistant(app)
    if app.config["APP_ENV"] == "development":
        from .product_search.controller import page_preview
        from .product_search.gift_queries import gift_queries

        prototype = Blueprint("prototype", __name__, static_folder="../prototype", static_url_path="")
        prototype.add_url_rule("/", "index", lambda: prototype.send_static_file("index.html"))
        app.register_blueprint(prototype, url_prefix="/prototype")
        app.register_blueprint(gift_queries)
        app.register_blueprint(page_preview)
    return app
