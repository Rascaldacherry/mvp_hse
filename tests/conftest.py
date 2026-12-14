import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pytest
import sqlalchemy as sa
from flask_migrate import upgrade
from sqlalchemy.schema import CreateSchema, DropSchema

from gifty import create_app
from gifty.extensions import db


ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = str(ROOT / "migrations")
PYTEST_WORK_DIR = ROOT / ".pytest-work"
BACKENDS = ["sqlite"]
if os.getenv("TEST_POSTGRES_URL"):
    BACKENDS.append("postgresql")


def pytest_configure():
    # Create the cache directory with inherited workspace permissions.
    PYTEST_WORK_DIR.mkdir(exist_ok=True)


@pytest.fixture
def instance_dir():
    with TemporaryDirectory(prefix="instance-", dir=PYTEST_WORK_DIR) as directory:
        yield Path(directory)


@pytest.fixture(autouse=True)
def isolate_search_modes(monkeypatch):
    # A developer's Flask launch settings must never start live searches in tests.
    for key in ("WB_MODE", "WB_BROWSER_WINDOW", "OZON_MODE", "AVITO_MODE", "GIFT_QUERY_MODE", "PRODUCT_SEARCH_WINDOW"):
        monkeypatch.delenv(key, raising=False)


@pytest.fixture(params=BACKENDS)
def database_app(request, instance_dir):
    if request.param == "sqlite":
        app = create_app({
            "TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///test.sqlite3",
        }, instance_path=str(instance_dir))
        with app.app_context():
            try:
                yield app
            finally:
                db.session.remove()
                db.engine.dispose()
        return

    url = sa.make_url(os.environ["TEST_POSTGRES_URL"])
    assert url.drivername in {"postgresql", "postgresql+psycopg"}
    url = url.set(drivername="postgresql+psycopg")
    admin = sa.create_engine(url)
    schema_name = f"gifty_test_{uuid4().hex}"
    with admin.begin() as connection:
        connection.execute(CreateSchema(schema_name))
    try:
        app = create_app({
            "TESTING": True, "SQLALCHEMY_DATABASE_URI": url,
            "SQLALCHEMY_ENGINE_OPTIONS": {"connect_args": {"options": f"-c search_path={schema_name}"}},
        })
        with app.app_context():
            try:
                yield app
            finally:
                db.session.remove()
                db.engine.dispose()
    finally:
        with admin.begin() as connection:
            connection.execute(DropSchema(schema_name, cascade=True))
        admin.dispose()


@pytest.fixture
def migrated_db(database_app):
    upgrade(directory=MIGRATIONS)
    return db
