"""MVP gift selection schema

Revision ID: 0001
Revises:
Create Date: 2026-12-09 19:16:09.784403

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'interests',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('category', sa.String(length=80), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_interests')),
        sa.UniqueConstraint('category', 'name', name=op.f('uq_interests_category_name')),
    )
    op.create_table(
        'marketplaces',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('website_url', sa.Text(), nullable=False),
        sa.Column('logo_url', sa.Text(), nullable=True),
        sa.Column('integration_type', sa.String(length=32), server_default='manual', nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_marketplaces')),
        sa.UniqueConstraint('name', name=op.f('uq_marketplaces_name')),
    )
    op.create_table(
        'product_categories',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('parent_id', sa.Integer(), nullable=True),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('slug', sa.String(length=120), nullable=False),
        sa.CheckConstraint('parent_id <> id', name=op.f('ck_product_categories_not_own_parent')),
        sa.ForeignKeyConstraint(['parent_id'], ['product_categories.id'], name=op.f('fk_product_categories_parent_id'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_product_categories')),
        sa.UniqueConstraint('slug', name=op.f('uq_product_categories_slug')),
    )
    with op.batch_alter_table('product_categories', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_product_categories_parent_id'), ['parent_id'], unique=False)

    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(length=254), nullable=False),
        sa.Column('username', sa.String(length=80), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('first_name', sa.String(length=100), nullable=True),
        sa.Column('last_name', sa.String(length=100), nullable=True),
        sa.Column('avatar_url', sa.Text(), nullable=True),
        sa.Column('role', sa.String(length=16), server_default='user', nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column('email_verified', sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column('last_login_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint("role IN ('user', 'seller', 'admin')", name=op.f('ck_users_role')),
        sa.CheckConstraint('email = lower(trim(email)) AND length(email) > 0', name=op.f('ck_users_email')),
        sa.CheckConstraint('username = lower(trim(username)) AND length(username) > 0', name=op.f('ck_users_username')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
        sa.UniqueConstraint('email', name=op.f('uq_users_email')),
        sa.UniqueConstraint('username', name=op.f('uq_users_username')),
    )
    op.create_table(
        'products',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('category_id', sa.Integer(), nullable=True),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('brand', sa.String(length=120), nullable=True),
        sa.Column('model', sa.String(length=120), nullable=True),
        sa.Column('barcode', sa.String(length=32), nullable=True),
        sa.Column('image_url', sa.Text(), nullable=True),
        sa.Column('attributes', sa.JSON(none_as_null=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['category_id'], ['product_categories.id'], name=op.f('fk_products_category_id'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_products')),
        sa.UniqueConstraint('barcode', name=op.f('uq_products_barcode')),
    )
    with op.batch_alter_table('products', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_products_category_id'), ['category_id'], unique=False)

    op.create_table(
        'recipients',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('avatar_url', sa.Text(), nullable=True),
        sa.Column('gender', sa.String(length=30), nullable=True),
        sa.Column('birth_date', sa.Date(), nullable=True),
        sa.Column('age_category', sa.String(length=40), nullable=True),
        sa.Column('relationship_type', sa.String(length=40), nullable=True),
        sa.Column('relationship_description', sa.Text(), nullable=True),
        sa.Column('city', sa.String(length=120), nullable=True),
        sa.Column('preferred_budget_min', sa.BigInteger(), nullable=True),
        sa.Column('preferred_budget_max', sa.BigInteger(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint('(preferred_budget_min IS NULL OR preferred_budget_min >= 0) AND (preferred_budget_max IS NULL OR preferred_budget_max >= 0) AND (preferred_budget_min IS NULL OR preferred_budget_max IS NULL OR preferred_budget_min <= preferred_budget_max)', name=op.f('ck_recipients_preferred_budget_min_range')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_recipients_user_id'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_recipients')),
        sa.UniqueConstraint('id', 'user_id', name=op.f('uq_recipients_id_user_id')),
    )
    with op.batch_alter_table('recipients', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_recipients_user_id'), ['user_id'], unique=False)

    op.create_table(
        'user_sessions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('guest_id', sa.String(length=64), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=False),
        sa.Column('ended_at', sa.DateTime(), nullable=True),
        sa.Column('device_type', sa.String(length=32), nullable=True),
        sa.Column('traffic_source', sa.String(length=80), nullable=True),
        sa.Column('utm_source', sa.String(length=120), nullable=True),
        sa.Column('utm_medium', sa.String(length=120), nullable=True),
        sa.Column('utm_campaign', sa.String(length=120), nullable=True),
        sa.CheckConstraint('(user_id IS NOT NULL AND guest_id IS NULL) OR (user_id IS NULL AND guest_id IS NOT NULL)', name=op.f('ck_user_sessions_one_actor')),
        sa.CheckConstraint('ended_at >= started_at', name=op.f('ck_user_sessions_duration')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_user_sessions_user_id'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_user_sessions')),
    )
    with op.batch_alter_table('user_sessions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_user_sessions_guest_id'), ['guest_id'], unique=False)
        batch_op.create_index('ix_user_sessions_started_at', ['started_at'], unique=False)
        batch_op.create_index('ix_user_sessions_user_id_started_at', ['user_id', 'started_at'], unique=False)

    op.create_table(
        'user_settings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('language', sa.String(length=16), server_default='ru', nullable=False),
        sa.Column('timezone', sa.String(length=64), server_default='Europe/Moscow', nullable=False),
        sa.Column('city', sa.String(length=120), nullable=True),
        sa.Column('currency', sa.String(length=3), server_default='RUB', nullable=False),
        sa.Column('email_notifications', sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column('reminder_notifications', sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column('ai_personalization_enabled', sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_user_settings_user_id'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_user_settings')),
        sa.UniqueConstraint('user_id', name=op.f('uq_user_settings_user_id')),
    )
    op.create_table(
        'ai_conversations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('guest_session_id', sa.Integer(), nullable=True),
        sa.Column('recipient_id', sa.Integer(), nullable=True),
        sa.Column('title', sa.String(length=200), nullable=True),
        sa.Column('status', sa.String(length=16), server_default='active', nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint("status IN ('active', 'archived')", name=op.f('ck_ai_conversations_status')),
        sa.CheckConstraint('(user_id IS NOT NULL AND guest_session_id IS NULL) OR (user_id IS NULL AND guest_session_id IS NOT NULL)', name=op.f('ck_ai_conversations_one_actor')),
        sa.CheckConstraint('recipient_id IS NULL OR user_id IS NOT NULL', name=op.f('ck_ai_conversations_recipient_owner')),
        sa.ForeignKeyConstraint(['guest_session_id'], ['user_sessions.id'], name=op.f('fk_ai_conversations_guest_session_id'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['recipient_id', 'user_id'], ['recipients.id', 'recipients.user_id'], name=op.f('fk_ai_conversations_recipient_id_user_id'), initially='DEFERRED', deferrable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_ai_conversations_user_id'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_ai_conversations')),
        sa.UniqueConstraint('id', 'guest_session_id', name=op.f('uq_ai_conversations_id_guest_session_id')),
        sa.UniqueConstraint('id', 'user_id', name=op.f('uq_ai_conversations_id_user_id')),
    )
    with op.batch_alter_table('ai_conversations', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_ai_conversations_guest_session_id'), ['guest_session_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ai_conversations_recipient_id'), ['recipient_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ai_conversations_user_id'), ['user_id'], unique=False)

    op.create_table(
        'product_offers',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('product_id', sa.Integer(), nullable=False),
        sa.Column('marketplace_id', sa.Integer(), nullable=False),
        sa.Column('external_product_id', sa.String(length=150), nullable=True),
        sa.Column('external_offer_id', sa.String(length=150), nullable=True),
        sa.Column('product_url', sa.Text(), nullable=False),
        sa.Column('price', sa.BigInteger(), nullable=False),
        sa.Column('original_price', sa.BigInteger(), nullable=True),
        sa.Column('currency', sa.String(length=3), server_default='RUB', nullable=False),
        sa.Column('availability', sa.String(length=16), server_default='unknown', nullable=False),
        sa.Column('stock_quantity', sa.Integer(), nullable=True),
        sa.Column('rating', sa.Numeric(precision=3, scale=2), nullable=True),
        sa.Column('reviews_count', sa.Integer(), nullable=True),
        sa.Column('is_promoted', sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column('source', sa.String(length=32), server_default='manual', nullable=False),
        sa.Column('last_updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint("availability IN ('unknown', 'in_stock', 'out_of_stock', 'preorder')", name=op.f('ck_product_offers_availability')),
        sa.CheckConstraint('price >= 0 AND (original_price IS NULL OR original_price >= 0)', name=op.f('ck_product_offers_prices')),
        sa.CheckConstraint('rating BETWEEN 0 AND 5', name=op.f('ck_product_offers_rating')),
        sa.CheckConstraint('reviews_count >= 0', name=op.f('ck_product_offers_reviews_count')),
        sa.CheckConstraint('stock_quantity >= 0', name=op.f('ck_product_offers_stock_quantity')),
        sa.ForeignKeyConstraint(['marketplace_id'], ['marketplaces.id'], name=op.f('fk_product_offers_marketplace_id')),
        sa.ForeignKeyConstraint(['product_id'], ['products.id'], name=op.f('fk_product_offers_product_id')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_product_offers')),
        sa.UniqueConstraint('marketplace_id', 'external_offer_id', name=op.f('uq_product_offers_marketplace_id_external_offer_id')),
    )
    with op.batch_alter_table('product_offers', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_product_offers_product_id'), ['product_id'], unique=False)

    op.create_table(
        'recipient_interests',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('recipient_id', sa.Integer(), nullable=False),
        sa.Column('interest_id', sa.Integer(), nullable=False),
        sa.Column('weight', sa.SmallInteger(), server_default='50', nullable=False),
        sa.Column('confidence', sa.SmallInteger(), nullable=True),
        sa.Column('source_type', sa.String(length=16), server_default='manual', nullable=False),
        sa.Column('source_description', sa.Text(), nullable=True),
        sa.Column('is_confirmed', sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint("source_type IN ('manual', 'text', 'social', 'image', 'feedback')", name=op.f('ck_recipient_interests_source_type')),
        sa.CheckConstraint('confidence BETWEEN 0 AND 100', name=op.f('ck_recipient_interests_confidence_range')),
        sa.CheckConstraint('weight BETWEEN 0 AND 100', name=op.f('ck_recipient_interests_weight_range')),
        sa.ForeignKeyConstraint(['interest_id'], ['interests.id'], name=op.f('fk_recipient_interests_interest_id')),
        sa.ForeignKeyConstraint(['recipient_id'], ['recipients.id'], name=op.f('fk_recipient_interests_recipient_id'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_recipient_interests')),
        sa.UniqueConstraint('recipient_id', 'interest_id', name=op.f('uq_recipient_interests_recipient_id_interest_id')),
    )
    op.create_table(
        'recipient_preferences',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('recipient_id', sa.Integer(), nullable=False),
        sa.Column('preference_type', sa.String(length=40), nullable=False),
        sa.Column('value', sa.String(length=255), nullable=False),
        sa.Column('is_positive', sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['recipient_id'], ['recipients.id'], name=op.f('fk_recipient_preferences_recipient_id'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_recipient_preferences')),
        sa.UniqueConstraint('recipient_id', 'preference_type', 'value', name=op.f('uq_recipient_preferences_recipient_id_preference_type_value')),
    )
    op.create_table(
        'ai_messages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('conversation_id', sa.Integer(), nullable=False),
        sa.Column('role', sa.String(length=16), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('input_type', sa.String(length=16), server_default='text', nullable=False),
        sa.Column('model_name', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint("input_type IN ('text', 'voice', 'image', 'social_link')", name=op.f('ck_ai_messages_input_type')),
        sa.CheckConstraint("role IN ('user', 'assistant', 'system')", name=op.f('ck_ai_messages_role')),
        sa.ForeignKeyConstraint(['conversation_id'], ['ai_conversations.id'], name=op.f('fk_ai_messages_conversation_id'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_ai_messages')),
    )
    with op.batch_alter_table('ai_messages', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_ai_messages_conversation_id'), ['conversation_id'], unique=False)

    op.create_table(
        'favorites',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('product_offer_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['product_offer_id'], ['product_offers.id'], name=op.f('fk_favorites_product_offer_id'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_favorites_user_id'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_favorites')),
        sa.UniqueConstraint('user_id', 'product_offer_id', name=op.f('uq_favorites_user_id_product_offer_id')),
    )
    with op.batch_alter_table('favorites', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_favorites_product_offer_id'), ['product_offer_id'], unique=False)

    op.create_table(
        'gift_requests',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('guest_session_id', sa.Integer(), nullable=True),
        sa.Column('recipient_id', sa.Integer(), nullable=True),
        sa.Column('conversation_id', sa.Integer(), nullable=True),
        sa.Column('occasion', sa.String(length=100), nullable=True),
        sa.Column('budget_min', sa.BigInteger(), nullable=True),
        sa.Column('budget_max', sa.BigInteger(), nullable=True),
        sa.Column('currency', sa.String(length=3), server_default='RUB', nullable=False),
        sa.Column('delivery_city', sa.String(length=120), nullable=True),
        sa.Column('delivery_deadline', sa.Date(), nullable=True),
        sa.Column('gift_style', sa.String(length=16), server_default='mixed', nullable=False),
        sa.Column('input_method', sa.String(length=16), nullable=False),
        sa.Column('prompt', sa.Text(), nullable=True),
        sa.Column('structured_requirements', sa.JSON(none_as_null=True), nullable=True),
        sa.Column('status', sa.String(length=16), server_default='pending', nullable=False),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint("gift_style IN ('traditional', 'original', 'mixed')", name=op.f('ck_gift_requests_gift_style')),
        sa.CheckConstraint("input_method IN ('quiz', 'text', 'voice', 'image', 'social')", name=op.f('ck_gift_requests_input_method')),
        sa.CheckConstraint("status IN ('pending', 'processing', 'completed', 'failed', 'canceled')", name=op.f('ck_gift_requests_status')),
        sa.CheckConstraint('(budget_min IS NULL OR budget_min >= 0) AND (budget_max IS NULL OR budget_max >= 0) AND (budget_min IS NULL OR budget_max IS NULL OR budget_min <= budget_max)', name=op.f('ck_gift_requests_budget_min_range')),
        sa.CheckConstraint('(user_id IS NOT NULL AND guest_session_id IS NULL) OR (user_id IS NULL AND guest_session_id IS NOT NULL)', name=op.f('ck_gift_requests_one_actor')),
        sa.CheckConstraint('recipient_id IS NULL OR user_id IS NOT NULL', name=op.f('ck_gift_requests_recipient_owner')),
        sa.ForeignKeyConstraint(['conversation_id', 'guest_session_id'], ['ai_conversations.id', 'ai_conversations.guest_session_id'], name=op.f('fk_gift_requests_conversation_id_guest_session_id'), initially='DEFERRED', deferrable=True),
        sa.ForeignKeyConstraint(['conversation_id', 'user_id'], ['ai_conversations.id', 'ai_conversations.user_id'], name=op.f('fk_gift_requests_conversation_id_user_id'), initially='DEFERRED', deferrable=True),
        sa.ForeignKeyConstraint(['guest_session_id'], ['user_sessions.id'], name=op.f('fk_gift_requests_guest_session_id'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['recipient_id', 'user_id'], ['recipients.id', 'recipients.user_id'], name=op.f('fk_gift_requests_recipient_id_user_id'), initially='DEFERRED', deferrable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_gift_requests_user_id'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_gift_requests')),
    )
    with op.batch_alter_table('gift_requests', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_gift_requests_conversation_id'), ['conversation_id'], unique=False)
        batch_op.create_index('ix_gift_requests_created_at', ['created_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_gift_requests_guest_session_id'), ['guest_session_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_gift_requests_recipient_id'), ['recipient_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_gift_requests_user_id'), ['user_id'], unique=False)

    op.create_table(
        'analytics_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('event_id', sa.String(length=64), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('session_id', sa.Integer(), nullable=True),
        sa.Column('gift_request_id', sa.Integer(), nullable=True),
        sa.Column('event_type', sa.String(length=64), nullable=False),
        sa.Column('entity_type', sa.String(length=64), nullable=True),
        sa.Column('entity_id', sa.Integer(), nullable=True),
        sa.Column('properties', sa.JSON(none_as_null=True), nullable=True),
        sa.Column('occurred_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint('(entity_type IS NULL AND entity_id IS NULL) OR (entity_type IS NOT NULL AND entity_id IS NOT NULL)', name=op.f('ck_analytics_events_entity_pair')),
        sa.ForeignKeyConstraint(['gift_request_id'], ['gift_requests.id'], name=op.f('fk_analytics_events_gift_request_id'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['session_id'], ['user_sessions.id'], name=op.f('fk_analytics_events_session_id'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_analytics_events_user_id'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_analytics_events')),
        sa.UniqueConstraint('event_id', name=op.f('uq_analytics_events_event_id')),
    )
    with op.batch_alter_table('analytics_events', schema=None) as batch_op:
        batch_op.create_index('ix_analytics_events_event_type_occurred_at', ['event_type', 'occurred_at'], unique=False)
        batch_op.create_index('ix_analytics_events_gift_request_id_event_type_occurred_at', ['gift_request_id', 'event_type', 'occurred_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_analytics_events_occurred_at'), ['occurred_at'], unique=False)
        batch_op.create_index('ix_analytics_events_session_id_event_type_occurred_at', ['session_id', 'event_type', 'occurred_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_analytics_events_user_id'), ['user_id'], unique=False)

    op.create_table(
        'gift_ideas',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('gift_request_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category_id', sa.Integer(), nullable=True),
        sa.Column('recommendation_reason', sa.Text(), nullable=True),
        sa.Column('estimated_price_min', sa.BigInteger(), nullable=True),
        sa.Column('estimated_price_max', sa.BigInteger(), nullable=True),
        sa.Column('interest_score', sa.SmallInteger(), nullable=True),
        sa.Column('context_score', sa.SmallInteger(), nullable=True),
        sa.Column('budget_score', sa.SmallInteger(), nullable=True),
        sa.Column('originality_score', sa.SmallInteger(), nullable=True),
        sa.Column('overall_score', sa.SmallInteger(), nullable=True),
        sa.Column('rank_position', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint('(estimated_price_min IS NULL OR estimated_price_min >= 0) AND (estimated_price_max IS NULL OR estimated_price_max >= 0) AND (estimated_price_min IS NULL OR estimated_price_max IS NULL OR estimated_price_min <= estimated_price_max)', name=op.f('ck_gift_ideas_estimated_price_min_range')),
        sa.CheckConstraint('budget_score BETWEEN 0 AND 100', name=op.f('ck_gift_ideas_budget_score_range')),
        sa.CheckConstraint('context_score BETWEEN 0 AND 100', name=op.f('ck_gift_ideas_context_score_range')),
        sa.CheckConstraint('interest_score BETWEEN 0 AND 100', name=op.f('ck_gift_ideas_interest_score_range')),
        sa.CheckConstraint('originality_score BETWEEN 0 AND 100', name=op.f('ck_gift_ideas_originality_score_range')),
        sa.CheckConstraint('overall_score BETWEEN 0 AND 100', name=op.f('ck_gift_ideas_overall_score_range')),
        sa.CheckConstraint('rank_position > 0', name=op.f('ck_gift_ideas_rank_position')),
        sa.ForeignKeyConstraint(['category_id'], ['product_categories.id'], name=op.f('fk_gift_ideas_category_id'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['gift_request_id'], ['gift_requests.id'], name=op.f('fk_gift_ideas_gift_request_id'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_gift_ideas')),
        sa.UniqueConstraint('gift_request_id', 'rank_position', name=op.f('uq_gift_ideas_gift_request_id_rank_position')),
    )
    op.create_table(
        'recommendations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('gift_idea_id', sa.Integer(), nullable=False),
        sa.Column('product_offer_id', sa.Integer(), nullable=False),
        sa.Column('relevance_score', sa.SmallInteger(), nullable=True),
        sa.Column('budget_score', sa.SmallInteger(), nullable=True),
        sa.Column('delivery_score', sa.SmallInteger(), nullable=True),
        sa.Column('recommendation_reason', sa.Text(), nullable=True),
        sa.Column('rank_position', sa.Integer(), nullable=False),
        sa.Column('price_at_recommendation', sa.BigInteger(), nullable=False),
        sa.Column('currency', sa.String(length=3), server_default='RUB', nullable=False),
        sa.Column('delivery_date_at_recommendation', sa.Date(), nullable=True),
        sa.Column('recommendation_type', sa.String(length=24), server_default='best_match', nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint("recommendation_type IN ('best_match', 'lowest_price', 'fastest_delivery', 'original_gift', 'local_brand')", name=op.f('ck_recommendations_recommendation_type')),
        sa.CheckConstraint('budget_score BETWEEN 0 AND 100', name=op.f('ck_recommendations_budget_score_range')),
        sa.CheckConstraint('delivery_score BETWEEN 0 AND 100', name=op.f('ck_recommendations_delivery_score_range')),
        sa.CheckConstraint('price_at_recommendation >= 0', name=op.f('ck_recommendations_price_at_recommendation')),
        sa.CheckConstraint('rank_position > 0', name=op.f('ck_recommendations_rank_position')),
        sa.CheckConstraint('relevance_score BETWEEN 0 AND 100', name=op.f('ck_recommendations_relevance_score_range')),
        sa.ForeignKeyConstraint(['gift_idea_id'], ['gift_ideas.id'], name=op.f('fk_recommendations_gift_idea_id'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['product_offer_id'], ['product_offers.id'], name=op.f('fk_recommendations_product_offer_id')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_recommendations')),
        sa.UniqueConstraint('gift_idea_id', 'product_offer_id', 'recommendation_type', name=op.f('uq_recommendations_gift_idea_id_product_offer_id_recommendation_type')),
        sa.UniqueConstraint('gift_idea_id', 'rank_position', name=op.f('uq_recommendations_gift_idea_id_rank_position')),
    )
    with op.batch_alter_table('recommendations', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_recommendations_product_offer_id'), ['product_offer_id'], unique=False)



def downgrade():
    with op.batch_alter_table('recommendations', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_recommendations_product_offer_id'))

    op.drop_table('recommendations')
    op.drop_table('gift_ideas')
    with op.batch_alter_table('analytics_events', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_analytics_events_user_id'))
        batch_op.drop_index('ix_analytics_events_session_id_event_type_occurred_at')
        batch_op.drop_index(batch_op.f('ix_analytics_events_occurred_at'))
        batch_op.drop_index('ix_analytics_events_gift_request_id_event_type_occurred_at')
        batch_op.drop_index('ix_analytics_events_event_type_occurred_at')

    op.drop_table('analytics_events')
    with op.batch_alter_table('gift_requests', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_gift_requests_user_id'))
        batch_op.drop_index(batch_op.f('ix_gift_requests_recipient_id'))
        batch_op.drop_index(batch_op.f('ix_gift_requests_guest_session_id'))
        batch_op.drop_index('ix_gift_requests_created_at')
        batch_op.drop_index(batch_op.f('ix_gift_requests_conversation_id'))

    op.drop_table('gift_requests')
    with op.batch_alter_table('favorites', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_favorites_product_offer_id'))

    op.drop_table('favorites')
    with op.batch_alter_table('ai_messages', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_ai_messages_conversation_id'))

    op.drop_table('ai_messages')
    op.drop_table('recipient_preferences')
    op.drop_table('recipient_interests')
    with op.batch_alter_table('product_offers', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_product_offers_product_id'))

    op.drop_table('product_offers')
    with op.batch_alter_table('ai_conversations', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_ai_conversations_user_id'))
        batch_op.drop_index(batch_op.f('ix_ai_conversations_recipient_id'))
        batch_op.drop_index(batch_op.f('ix_ai_conversations_guest_session_id'))

    op.drop_table('ai_conversations')
    op.drop_table('user_settings')
    with op.batch_alter_table('user_sessions', schema=None) as batch_op:
        batch_op.drop_index('ix_user_sessions_user_id_started_at')
        batch_op.drop_index('ix_user_sessions_started_at')
        batch_op.drop_index(batch_op.f('ix_user_sessions_guest_id'))

    op.drop_table('user_sessions')
    with op.batch_alter_table('recipients', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_recipients_user_id'))

    op.drop_table('recipients')
    with op.batch_alter_table('products', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_products_category_id'))

    op.drop_table('products')
    op.drop_table('users')
    with op.batch_alter_table('product_categories', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_product_categories_parent_id'))

    op.drop_table('product_categories')
    op.drop_table('marketplaces')
    op.drop_table('interests')
