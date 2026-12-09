import sqlalchemy as sa

from ..extensions import db
from .common import CreatedAt, Timestamps, actor_constraints, owned_foreign_key


class AIConversation(Timestamps, db.Model):
    __tablename__ = "ai_conversations"
    __table_args__ = (
        *actor_constraints(),
        sa.UniqueConstraint("id", "user_id"),
        sa.UniqueConstraint("id", "guest_session_id"),
        sa.CheckConstraint("status IN ('active', 'archived')", name="status"),
    )

    id = db.Column(sa.Integer, primary_key=True)
    user_id = db.Column(owned_foreign_key("users.id"), index=True)
    guest_session_id = db.Column(owned_foreign_key("user_sessions.id"), index=True)
    recipient_id = db.Column(sa.Integer, index=True)
    title = db.Column(sa.String(200))
    status = db.Column(sa.String(16), nullable=False, server_default="active")

    user = db.relationship("User")
    guest_session = db.relationship("UserSession")
    recipient = db.relationship("Recipient", viewonly=True)
    messages = db.relationship(
        "AIMessage", back_populates="conversation", cascade="all, delete-orphan",
        passive_deletes=True, order_by="AIMessage.id",
    )


class AIMessage(CreatedAt, db.Model):
    __tablename__ = "ai_messages"
    __table_args__ = (
        sa.CheckConstraint("role IN ('user', 'assistant', 'system')", name="role"),
        sa.CheckConstraint("input_type IN ('text', 'voice', 'image', 'social_link')", name="input_type"),
    )

    id = db.Column(sa.Integer, primary_key=True)
    conversation_id = db.Column(owned_foreign_key("ai_conversations.id"), nullable=False, index=True)
    role = db.Column(sa.String(16), nullable=False)
    content = db.Column(sa.Text, nullable=False)
    input_type = db.Column(sa.String(16), nullable=False, server_default="text")
    model_name = db.Column(sa.String(100))

    conversation = db.relationship("AIConversation", back_populates="messages")
