from datetime import datetime, timedelta, timezone

import pytest
import sqlalchemy as sa
from flask_migrate import check, downgrade, upgrade
from sqlalchemy.exc import IntegrityError, StatementError

from gifty.models import (
    AIConversation, AIMessage, AnalyticsEvent, Favorite, GiftIdea, GiftRequest, Interest,
    Marketplace, Product, ProductOffer, Recipient, RecipientInterest, Recommendation, User,
    UserSession, UserSettings,
)
from gifty.extensions import db
from gifty.services import (
    create_gift_request, delete_account, delete_conversation, delete_recipient, get_owned,
    new_guest_session, record_event,
)

from conftest import MIGRATIONS


EXPECTED_TABLES = set("""
    users user_settings recipients interests recipient_interests recipient_preferences
    ai_conversations ai_messages gift_requests gift_ideas product_categories marketplaces
    products product_offers recommendations favorites user_sessions analytics_events
""".split())


def new_user(name):
    user = User(email=f" {name.upper()}@example.test ", username=name)
    user.set_password(f"{name}-test-password")
    db.session.add(user)
    db.session.flush()
    return user


def rejects(*records):
    db.session.add_all(records)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_migration_round_trip(database_app):
    assert sa.inspect(db.engine).get_table_names() == []
    upgrade(directory=MIGRATIONS)
    assert set(sa.inspect(db.engine).get_table_names()) == EXPECTED_TABLES | {"alembic_version"}
    check(directory=MIGRATIONS)
    downgrade(directory=MIGRATIONS, revision="base")
    assert sa.inspect(db.engine).get_table_names() == ["alembic_version"]
    upgrade(directory=MIGRATIONS)
    check(directory=MIGRATIONS)


def test_accounts_settings_and_utc(migrated_db):
    alice = new_user("alice")
    assert alice.email == "alice@example.test"
    assert alice.check_password("alice-test-password")
    assert not alice.check_password("incorrect")
    assert "alice-test-password" not in alice.password_hash
    alice.settings = UserSettings()
    alice.last_login_at = datetime(2026, 12, 9, 12, tzinfo=timezone(timedelta(hours=3)))
    db.session.commit()
    assert alice.last_login_at == datetime(2026, 12, 9, 9, tzinfo=timezone.utc)
    assert alice.settings.timezone == "Europe/Moscow"
    assert not alice.settings.ai_personalization_enabled
    rejects(UserSettings(user_id=alice.id))

    duplicate = User(email=" ALICE@EXAMPLE.TEST ", username="other", password_hash=alice.password_hash)
    rejects(duplicate)
    alice.last_login_at = datetime(2026, 12, 9, 9)
    with pytest.raises(StatementError, match="include its time zone"):
        db.session.flush()
    db.session.rollback()


def test_scopes_and_database_foreign_keys(migrated_db):
    alice = new_user("alice")
    bob = new_user("bob")
    recipient = Recipient(user=alice, name="Recipient")
    guest, other_guest = new_guest_session(), new_guest_session()
    signed_in = UserSession(user=alice)
    db.session.add_all([recipient, signed_in])
    db.session.flush()
    conversation = AIConversation(user_id=alice.id, recipient_id=recipient.id)
    guest_conversation = AIConversation(guest_session=guest)
    db.session.add_all([conversation, guest_conversation])
    db.session.commit()

    with pytest.raises(LookupError):
        get_owned(Recipient, recipient.id, user_id=bob.id)
    with pytest.raises(LookupError):
        get_owned(AIConversation, guest_conversation.id, guest_session_id=other_guest.id)
    with pytest.raises(LookupError):
        create_gift_request(guest_session_id=signed_in.id, input_method="text")
    with pytest.raises(LookupError):
        create_gift_request(user_id=bob.id, conversation_id=conversation.id, input_method="text")
    rejects(Recipient(user_id=10_000, name="Missing owner"))
    rejects(Recipient(user_id=alice.id, name="Bad budget", preferred_budget_min=500, preferred_budget_max=10))
    rejects(AIConversation(user_id=bob.id, recipient_id=recipient.id))
    rejects(AIConversation(user_id=alice.id, guest_session_id=guest.id))
    rejects(AIConversation(guest_session_id=guest.id, recipient_id=recipient.id))
    rejects(GiftRequest(user_id=bob.id, conversation_id=conversation.id, input_method="text"))
    rejects(GiftRequest(guest_session_id=other_guest.id, conversation_id=guest_conversation.id, input_method="text"))

    request = create_gift_request(guest_session_id=guest.id, conversation_id=guest_conversation.id, input_method="text")
    db.session.flush()
    with pytest.raises(LookupError):
        record_event(event_id="wrong-guest", event_type="ideas_generated", session_id=other_guest.id,
                     gift_request_id=request.id)
    record_event(event_id="guest-event", event_type="ideas_generated", session_id=guest.id,
                 gift_request_id=request.id)
    db.session.commit()
    assert request.conversation.id == guest_conversation.id
    rejects(AnalyticsEvent(event_id="guest-event", event_type="ideas_generated", session_id=guest.id))
    delete_conversation(guest_conversation.id, guest_session_id=guest.id)
    db.session.commit()
    assert request.conversation_id is None


def test_product_uniqueness_and_history(migrated_db):
    alice = new_user("alice")
    alice.settings = UserSettings(currency="RUB")
    recipient = Recipient(user=alice, name="Recipient", city="Казань")
    interest = Interest(name="Кофе", category="Кулинария")
    recipient.interests.append(RecipientInterest(interest=interest, weight=85))
    conversation = AIConversation(user=alice)
    conversation.messages.append(AIMessage(role="user", content="Нужен подарок."))
    db.session.add_all([recipient, conversation])
    db.session.flush()
    conversation.recipient_id = recipient.id
    request = create_gift_request(user_id=alice.id, recipient_id=recipient.id,
                                  conversation_id=conversation.id, input_method="text")
    product = Product(title="Coffee set", barcode="0123456789012")
    market = Marketplace(name="Demo shop", website_url="https://shop.example")
    offer = ProductOffer(product=product, marketplace=market, product_url="https://shop.example/coffee",
                         external_offer_id="123", price=125_000)
    request.ideas.append(GiftIdea(title="Coffee set", rank_position=1, recommendations=[
        Recommendation(product_offer=offer, price_at_recommendation=offer.price, rank_position=1),
    ]))
    db.session.add(Favorite(user=alice, product_offer=offer))
    db.session.commit()
    rejects(Favorite(user_id=alice.id, product_offer_id=offer.id))
    rejects(RecipientInterest(recipient_id=recipient.id, interest_id=interest.id))
    rejects(RecipientInterest(recipient_id=recipient.id, interest=Interest(name="Bikes", category="Sport"),
                              weight=101))
    rejects(ProductOffer(product_id=product.id, marketplace_id=market.id, external_offer_id="123",
                         product_url=offer.product_url, price=95_000))

    recipient.city = "Тула"
    alice.settings.currency = "USD"
    offer.price = 130_000
    db.session.commit()
    recommendation = request.ideas[0].recommendations[0]
    assert recommendation.product_offer.price == 130_000
    assert recommendation.price_at_recommendation == 125_000
    assert request.structured_requirements["recipient_snapshot"]["city"] == "Казань"
    assert request.structured_requirements["recipient_snapshot"]["preferred_budget_currency"] == "RUB"
    assert request.structured_requirements["recipient_snapshot"]["interests"][0]["weight"] == 85

    delete_recipient(recipient.id, user_id=alice.id)
    delete_conversation(conversation.id, user_id=alice.id)
    db.session.commit()
    assert request.recipient_id is None
    assert request.conversation_id is None
    assert db.session.scalar(sa.select(sa.func.count(RecipientInterest.id))) == 0
    assert db.session.scalar(sa.select(sa.func.count(AIMessage.id))) == 0


def test_account_delete_cascades_and_keeps_shared_catalog(migrated_db, caplog):
    alice = new_user("alice")
    bob = new_user("bob")
    recipient = Recipient(user=alice, name="Recipient")
    session = UserSession(user=alice)
    alice.settings = UserSettings()
    db.session.add_all([recipient, session])
    db.session.flush()
    conversation = AIConversation(user=alice, recipient_id=recipient.id)
    conversation.messages.append(AIMessage(role="user", content="Gift search"))
    db.session.add(conversation)
    db.session.flush()
    request = create_gift_request(user_id=alice.id, recipient_id=recipient.id,
                                  conversation_id=conversation.id, input_method="text")
    request.ideas.append(GiftIdea(title="Gift idea", rank_position=1))
    db.session.flush()
    record_event(event_id="delete-event", event_type="gift_search_started", user_id=alice.id,
                 session_id=session.id, gift_request_id=request.id)
    db.session.add(Product(title="Shared catalog"))
    owner_id, other_id = alice.id, bob.id
    db.session.commit()

    with caplog.at_level("INFO"):
        delete_account(user_id=owner_id)
    assert "account_deleted" in caplog.messages
    db.session.remove()
    for model in (Recipient, UserSettings, UserSession, AIConversation, AIMessage, GiftRequest, GiftIdea, AnalyticsEvent):
        assert db.session.scalar(sa.select(sa.func.count(model.id))) == 0
    assert db.session.get(User, other_id) is not None
    assert db.session.scalar(sa.select(Product.title)) == "Shared catalog"
