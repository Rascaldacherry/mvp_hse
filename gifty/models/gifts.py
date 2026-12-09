import sqlalchemy as sa

from ..extensions import db
from ..types import UTCDateTime
from .common import CreatedAt, actor_constraints, amount_range, owned_foreign_key, percent


class GiftRequest(CreatedAt, db.Model):
    __tablename__ = "gift_requests"
    __table_args__ = (
        *actor_constraints(),
        sa.ForeignKeyConstraint(
            ["conversation_id", "user_id"], ["ai_conversations.id", "ai_conversations.user_id"],
            deferrable=True, initially="DEFERRED",
        ),
        sa.ForeignKeyConstraint(
            ["conversation_id", "guest_session_id"],
            ["ai_conversations.id", "ai_conversations.guest_session_id"],
            deferrable=True, initially="DEFERRED",
        ),
        amount_range("budget_min", "budget_max"),
        sa.CheckConstraint("gift_style IN ('traditional', 'original', 'mixed')", name="gift_style"),
        sa.CheckConstraint("input_method IN ('quiz', 'text', 'voice', 'image', 'social')", name="input_method"),
        sa.CheckConstraint("status IN ('pending', 'processing', 'completed', 'failed', 'canceled')", name="status"),
    )

    id = db.Column(sa.Integer, primary_key=True)
    user_id = db.Column(owned_foreign_key("users.id"), index=True)
    guest_session_id = db.Column(owned_foreign_key("user_sessions.id"), index=True)
    recipient_id = db.Column(sa.Integer, index=True)
    conversation_id = db.Column(sa.Integer, index=True)
    occasion = db.Column(sa.String(100))
    budget_min = db.Column(sa.BigInteger)
    budget_max = db.Column(sa.BigInteger)
    currency = db.Column(sa.String(3), nullable=False, server_default="RUB")
    delivery_city = db.Column(sa.String(120))
    delivery_deadline = db.Column(sa.Date)
    gift_style = db.Column(sa.String(16), nullable=False, server_default="mixed")
    input_method = db.Column(sa.String(16), nullable=False)
    prompt = db.Column(sa.Text)
    structured_requirements = db.Column(sa.JSON(none_as_null=True))
    status = db.Column(sa.String(16), nullable=False, server_default="pending")
    completed_at = db.Column(UTCDateTime())

    user = db.relationship("User")
    guest_session = db.relationship("UserSession")
    recipient = db.relationship("Recipient", viewonly=True)
    conversation = db.relationship(
        "AIConversation",
        primaryjoin=(
            "and_(foreign(GiftRequest.conversation_id) == AIConversation.id, "
            "or_(GiftRequest.user_id == AIConversation.user_id, "
            "GiftRequest.guest_session_id == AIConversation.guest_session_id))"
        ),
        viewonly=True,
    )
    ideas = db.relationship(
        "GiftIdea", back_populates="gift_request", cascade="all, delete-orphan",
        passive_deletes=True, order_by="GiftIdea.rank_position",
    )


sa.Index("ix_gift_requests_created_at", GiftRequest.created_at)


class GiftIdea(CreatedAt, db.Model):
    __tablename__ = "gift_ideas"
    __table_args__ = (
        sa.UniqueConstraint("gift_request_id", "rank_position"),
        amount_range("estimated_price_min", "estimated_price_max"),
        percent("interest_score"), percent("context_score"), percent("budget_score"),
        percent("originality_score"), percent("overall_score"),
        sa.CheckConstraint("rank_position > 0", name="rank_position"),
    )

    id = db.Column(sa.Integer, primary_key=True)
    gift_request_id = db.Column(owned_foreign_key("gift_requests.id"), nullable=False)
    title = db.Column(sa.String(255), nullable=False)
    description = db.Column(sa.Text)
    category_id = db.Column(db.ForeignKey("product_categories.id", ondelete="SET NULL"))
    recommendation_reason = db.Column(sa.Text)
    estimated_price_min = db.Column(sa.BigInteger)
    estimated_price_max = db.Column(sa.BigInteger)
    interest_score = db.Column(sa.SmallInteger)
    context_score = db.Column(sa.SmallInteger)
    budget_score = db.Column(sa.SmallInteger)
    originality_score = db.Column(sa.SmallInteger)
    overall_score = db.Column(sa.SmallInteger)
    rank_position = db.Column(sa.Integer, nullable=False)

    gift_request = db.relationship("GiftRequest", back_populates="ideas")
    category = db.relationship("ProductCategory")
    recommendations = db.relationship(
        "Recommendation", back_populates="gift_idea", cascade="all, delete-orphan",
        passive_deletes=True, order_by="Recommendation.rank_position",
    )


class Recommendation(CreatedAt, db.Model):
    __tablename__ = "recommendations"
    __table_args__ = (
        sa.UniqueConstraint("gift_idea_id", "rank_position"),
        sa.UniqueConstraint("gift_idea_id", "product_offer_id", "recommendation_type"),
        percent("relevance_score"), percent("budget_score"), percent("delivery_score"),
        sa.CheckConstraint("price_at_recommendation >= 0", name="price_at_recommendation"),
        sa.CheckConstraint("rank_position > 0", name="rank_position"),
        sa.CheckConstraint(
            "recommendation_type IN ('best_match', 'lowest_price', 'fastest_delivery', "
            "'original_gift', 'local_brand')", name="recommendation_type",
        ),
    )

    id = db.Column(sa.Integer, primary_key=True)
    gift_idea_id = db.Column(owned_foreign_key("gift_ideas.id"), nullable=False)
    product_offer_id = db.Column(db.ForeignKey("product_offers.id"), nullable=False, index=True)
    relevance_score = db.Column(sa.SmallInteger)
    budget_score = db.Column(sa.SmallInteger)
    delivery_score = db.Column(sa.SmallInteger)
    recommendation_reason = db.Column(sa.Text)
    rank_position = db.Column(sa.Integer, nullable=False)
    price_at_recommendation = db.Column(sa.BigInteger, nullable=False)
    currency = db.Column(sa.String(3), nullable=False, server_default="RUB")
    delivery_date_at_recommendation = db.Column(sa.Date)
    recommendation_type = db.Column(sa.String(24), nullable=False, server_default="best_match")

    gift_idea = db.relationship("GiftIdea", back_populates="recommendations")
    product_offer = db.relationship("ProductOffer")


class Favorite(CreatedAt, db.Model):
    __tablename__ = "favorites"
    __table_args__ = (sa.UniqueConstraint("user_id", "product_offer_id"),)

    id = db.Column(sa.Integer, primary_key=True)
    user_id = db.Column(owned_foreign_key("users.id"), nullable=False)
    product_offer_id = db.Column(owned_foreign_key("product_offers.id"), nullable=False, index=True)

    user = db.relationship("User")
    product_offer = db.relationship("ProductOffer")
