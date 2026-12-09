import sqlalchemy as sa

from ..extensions import db
from .common import CreatedAt, Timestamps, amount_range, owned_foreign_key, percent


class Recipient(Timestamps, db.Model):
    __tablename__ = "recipients"
    __table_args__ = (
        sa.UniqueConstraint("id", "user_id"),
        amount_range("preferred_budget_min", "preferred_budget_max"),
    )

    id = db.Column(sa.Integer, primary_key=True)
    user_id = db.Column(owned_foreign_key("users.id"), nullable=False, index=True)
    name = db.Column(sa.String(120), nullable=False)
    avatar_url = db.Column(sa.Text)
    gender = db.Column(sa.String(30))
    birth_date = db.Column(sa.Date)
    age_category = db.Column(sa.String(40))
    relationship_type = db.Column(sa.String(40))
    relationship_description = db.Column(sa.Text)
    city = db.Column(sa.String(120))
    preferred_budget_min = db.Column(sa.BigInteger)
    preferred_budget_max = db.Column(sa.BigInteger)
    description = db.Column(sa.Text)
    notes = db.Column(sa.Text)

    user = db.relationship("User")
    interests = db.relationship(
        "RecipientInterest", back_populates="recipient", cascade="all, delete-orphan",
        passive_deletes=True,
    )
    preferences = db.relationship(
        "RecipientPreference", back_populates="recipient", cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Interest(db.Model):
    __tablename__ = "interests"
    __table_args__ = (sa.UniqueConstraint("category", "name"),)

    id = db.Column(sa.Integer, primary_key=True)
    name = db.Column(sa.String(120), nullable=False)
    category = db.Column(sa.String(80), nullable=False)
    description = db.Column(sa.Text)


class RecipientInterest(Timestamps, db.Model):
    __tablename__ = "recipient_interests"
    __table_args__ = (
        sa.UniqueConstraint("recipient_id", "interest_id"),
        percent("weight"), percent("confidence"),
        sa.CheckConstraint(
            "source_type IN ('manual', 'text', 'social', 'image', 'feedback')",
            name="source_type",
        ),
    )

    id = db.Column(sa.Integer, primary_key=True)
    recipient_id = db.Column(owned_foreign_key("recipients.id"), nullable=False)
    interest_id = db.Column(db.ForeignKey("interests.id"), nullable=False)
    weight = db.Column(sa.SmallInteger, nullable=False, server_default="50")
    confidence = db.Column(sa.SmallInteger)
    source_type = db.Column(sa.String(16), nullable=False, server_default="manual")
    source_description = db.Column(sa.Text)
    is_confirmed = db.Column(sa.Boolean, nullable=False, server_default=sa.false())

    recipient = db.relationship("Recipient", back_populates="interests")
    interest = db.relationship("Interest")


class RecipientPreference(CreatedAt, db.Model):
    __tablename__ = "recipient_preferences"
    __table_args__ = (sa.UniqueConstraint("recipient_id", "preference_type", "value"),)

    id = db.Column(sa.Integer, primary_key=True)
    recipient_id = db.Column(owned_foreign_key("recipients.id"), nullable=False)
    preference_type = db.Column(sa.String(40), nullable=False)
    value = db.Column(sa.String(255), nullable=False)
    is_positive = db.Column(sa.Boolean, nullable=False, server_default=sa.true())

    recipient = db.relationship("Recipient", back_populates="preferences")
