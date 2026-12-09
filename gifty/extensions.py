import sqlite3

from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import DateTime, MetaData, event
from sqlalchemy.engine import Engine
from sqlalchemy.sql.elements import False_, True_

from .types import UTCDateTime


db = SQLAlchemy(
    metadata=MetaData(naming_convention={
        "pk": "pk_%(table_name)s",
        "fk": "fk_%(table_name)s_%(column_0_N_name)s",
        "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "ix": "ix_%(table_name)s_%(column_0_N_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
    })
)


def render_migration_item(kind, value, context):
    if kind == "type" and isinstance(value, UTCDateTime):
        return "sa.DateTime()"
    if kind == "server_default":
        if isinstance(getattr(value, "arg", None), True_):
            return "sa.true()"
        if isinstance(getattr(value, "arg", None), False_):
            return "sa.false()"
    return False


migrate = Migrate(render_item=render_migration_item)


@event.listens_for(Engine, "connect")
def enforce_sqlite_foreign_keys(connection, _):
    if isinstance(connection, sqlite3.Connection):
        autocommit = getattr(connection, "autocommit", None)
        if autocommit is not None:
            connection.autocommit = True
        cursor = connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()
            if autocommit is not None:
                connection.autocommit = autocommit
