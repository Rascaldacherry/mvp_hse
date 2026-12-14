import sqlalchemy as sa
from sqlalchemy.orm import validates
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ..types import UTCDateTime
from .common import Timestamps, owned_foreign_key


class User(Timestamps, db.Model):
    __tablename__ = "users"
    __table_args__ = (
        sa.CheckConstraint("role IN ('user', 'seller', 'admin')", name="role"),
        sa.CheckConstraint("email = lower(trim(email)) AND length(email) > 0", name="email"),
        sa.CheckConstraint("username = lower(trim(username)) AND length(username) > 0", name="username"),
    )

    id = db.Column(sa.Integer, primary_key=True)
    email = db.Column(sa.String(254), nullable=False, unique=True)
    username = db.Column(sa.String(80), nullable=False, unique=True)
    password_hash = db.Column(sa.String(255), nullable=False)
    first_name = db.Column(sa.String(100))
    last_name = db.Column(sa.String(100))
    avatar_url = db.Column(sa.Text)
    role = db.Column(sa.String(16), nullable=False, server_default="user")
    is_active = db.Column(sa.Boolean, nullable=False, server_default=sa.true())
    email_verified = db.Column(sa.Boolean, nullable=False, server_default=sa.false())
    challenge = db.Column(sa.String(64))
    challenge_until = db.Column(UTCDateTime())
    workspace = db.Column(sa.JSON)
    workspace_version = db.Column(sa.Integer)
    last_login_at = db.Column(UTCDateTime())

    settings = db.relationship(
        "UserSettings", back_populates="user", uselist=False,
        cascade="all, delete-orphan", passive_deletes=True,
    )

    @validates("email", "username")
    def normalize_identifier(self, key, value):
        return value.strip().lower()

    def set_password(self, password):
        if not password:
            raise ValueError("Password must be nonempty.")
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return bool(self.password_hash) and check_password_hash(self.password_hash, password)


class UserSettings(Timestamps, db.Model):
    __tablename__ = "user_settings"

    id = db.Column(sa.Integer, primary_key=True)
    user_id = db.Column(owned_foreign_key("users.id"), nullable=False, unique=True)
    language = db.Column(sa.String(16), nullable=False, server_default="ru")
    timezone = db.Column(sa.String(64), nullable=False, server_default="Europe/Moscow")
    city = db.Column(sa.String(120))
    age = db.Column(sa.Integer)
    gender = db.Column(sa.String(8))
    currency = db.Column(sa.String(3), nullable=False, server_default="RUB")
    email_notifications = db.Column(sa.Boolean, nullable=False, server_default=sa.false())
    reminder_notifications = db.Column(sa.Boolean, nullable=False, server_default=sa.false())
    ai_personalization_enabled = db.Column(sa.Boolean, nullable=False, server_default=sa.false())

    user = db.relationship("User", back_populates="settings")
