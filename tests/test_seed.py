import sqlalchemy as sa
from flask_migrate import upgrade

from gifty import create_app
from gifty.extensions import db

from conftest import MIGRATIONS


def demo_app(instance_dir, *, app_env="development", filename="gifty_demo.sqlite3"):
    return create_app({
        "APP_ENV": app_env,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{filename}",
        "TESTING": True,
    }, instance_path=str(instance_dir))


def test_demo_seed_protected(instance_dir):
    for app in (demo_app(instance_dir, app_env="production"), demo_app(instance_dir, filename="regular.sqlite3")):
        result = app.test_cli_runner().invoke(args=["seed-demo"])
        assert result.exit_code == 1
        assert "Set APP_ENV=development" in result.output
        with app.app_context():
            db.engine.dispose()
        page = app.test_client().get("/preview/")
        assert page.status_code == 200 and "Демо-подборка подарков" in page.text
    assert not list(instance_dir.iterdir())


def test_demo_seed_idempotent(instance_dir):
    app = demo_app(instance_dir)
    runner = app.test_cli_runner()
    try:
        page = app.test_client().get("/preview/")
        assert page.status_code == 200 and "Демо-подборка подарков" in page.text
        missing_schema = runner.invoke(args=["seed-demo"])
        assert missing_schema.exit_code == 1 and "db upgrade" in missing_schema.output
        with app.app_context():
            upgrade(directory=MIGRATIONS)
        first = runner.invoke(args=["seed-demo"])
        assert first.exit_code == 0, first.output
        with app.app_context():
            baseline = {table.name: db.session.scalar(sa.select(sa.func.count()).select_from(table))
                        for table in db.metadata.sorted_tables}
        assert all(baseline.values())
        page = app.test_client().get("/preview/")
        assert page.status_code == 200
        assert "Набор для домашнего фильтр-кофе" in page.text
        assert "2\u00a0499\u00a0₽" in page.text
        assert "Демо-магазин" in page.text
        second = runner.invoke(args=["seed-demo"])
        assert second.exit_code == 0 and "already loaded" in second.output
        with app.app_context():
            assert baseline == {table.name: db.session.scalar(sa.select(sa.func.count()).select_from(table))
                                for table in db.metadata.sorted_tables}
    finally:
        with app.app_context():
            db.engine.dispose()
