from datetime import timedelta
from pathlib import Path
from secrets import token_urlsafe

import click
import sqlalchemy as sa
from flask import current_app
from flask.cli import with_appcontext
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .models import (
    AIConversation, AIMessage, Favorite, GiftIdea, Interest, Marketplace, Product, ProductCategory,
    ProductOffer, Recipient, RecipientInterest, RecipientPreference, Recommendation, User,
    UserSession, UserSettings,
)
from .services import create_gift_request, record_event
from .types import utc_now


DEMO_EMAIL = "mila@gifty.example"
DEMO_USERNAME = "demo_mila"


def is_demo_database():
    if current_app.config["APP_ENV"] != "development":
        return False
    url = db.engine.url
    if url.get_backend_name() != "sqlite" or not url.database:
        return False
    expected_path = Path(current_app.instance_path).resolve() / "gifty_demo.sqlite3"
    return Path(url.database).resolve() == expected_path


@click.command("seed-demo")
@with_appcontext
def seed_demo():
    """Load fictional fixtures into the dedicated development database."""
    if not is_demo_database():
        raise click.ClickException(
            "Set APP_ENV=development and DATABASE_URL=sqlite:///gifty_demo.sqlite3."
        )
    if not sa.inspect(db.engine).has_table("users"):
        raise click.ClickException("Run flask --app gifty db upgrade on the demo database first.")
    try:
        with db.session.begin():
            if demo_exists():
                click.echo("Demo data already loaded.")
                return
            if db.session.scalar(sa.select(User.id).limit(1)) is not None:
                raise click.ClickException("The dedicated demo database already contains user accounts.")
            populate_demo()
    except IntegrityError:
        if not demo_exists():
            raise
        click.echo("Demo data already loaded.")
        return
    click.echo("Demo data loaded.")


def demo_exists():
    return db.session.scalar(sa.select(User.id).where(
        User.email == DEMO_EMAIL, User.username == DEMO_USERNAME,
    )) is not None


def populate_demo():
    now = utc_now()
    started_at = now - timedelta(minutes=10)
    mila = User(email=DEMO_EMAIL, username=DEMO_USERNAME, first_name="Мила", created_at=started_at)
    nikita = User(email="nikita@gifty.example", username="demo_nikita", first_name="Никита")
    for user in (mila, nikita):
        user.set_password(token_urlsafe(24))

    mila.settings = UserSettings(city="Казань")
    recipient = Recipient(user=mila, name="Саша", city="Казань", age_category="adult",
                          relationship_type="friend", preferred_budget_max=350_000)
    recipient.interests.append(RecipientInterest(
        interest=Interest(name="Приготовление кофе", category="Кулинария"),
        weight=90, is_confirmed=True,
    ))
    recipient.preferences.append(RecipientPreference(preference_type="color", value="зелёный"))
    session = UserSession(user=mila, started_at=started_at, device_type="desktop", traffic_source="demo")
    db.session.add_all([nikita, recipient, session])
    db.session.flush()

    conversation = AIConversation(
        user_id=mila.id, recipient_id=recipient.id, title="Подарок любителю кофе",
    )
    conversation.messages.append(AIMessage(role="user", content="Подбери подарок для любителя кофе."))
    db.session.add(conversation)
    db.session.flush()

    request = create_gift_request(
        user_id=mila.id, recipient_id=recipient.id, conversation_id=conversation.id,
        occasion="День рождения", budget_min=150_000, budget_max=350_000,
        delivery_city="Казань", input_method="quiz", status="completed",
        created_at=started_at + timedelta(minutes=1), completed_at=started_at + timedelta(minutes=4),
    )
    category = ProductCategory(name="Кофе и чай", slug="demo-coffee-tea",
                               parent=ProductCategory(name="Кухня", slug="demo-kitchen"))
    idea = GiftIdea(title="Набор для домашнего фильтр-кофе", category=category, rank_position=1,
                    estimated_price_min=200_000, estimated_price_max=350_000, overall_score=93,
                    recommendation_reason="Подходит для экспериментов с разными сортами кофе.")
    request.ideas.append(idea)
    product = Product(category=category, title="Демо-набор «Бодрое утро»",
                      brand="Gifty Demo", model="GD-01")
    marketplace = Marketplace(name="Учебная витрина", website_url="https://market.gifty.example")
    saved_offer = ProductOffer(
        product=product, marketplace=marketplace, external_offer_id="demo-coffee-01",
        product_url="https://market.gifty.example/coffee", price=249_900,
        availability="in_stock", source="demo",
    )
    second_offer = ProductOffer(
        product=product, marketplace=Marketplace(name="Демо-магазин", website_url="https://shop.gifty.example"),
        external_offer_id="demo-coffee-02", product_url="https://shop.gifty.example/coffee",
        price=259_900, availability="in_stock", source="demo",
    )
    recommendation = Recommendation(product_offer=saved_offer,
                                       price_at_recommendation=saved_offer.price, rank_position=1)
    idea.recommendations.extend([recommendation, Recommendation(
        product_offer=second_offer, price_at_recommendation=second_offer.price,
        rank_position=2, recommendation_type="fastest_delivery",
        delivery_date_at_recommendation=now.date() + timedelta(days=1),
    )])
    db.session.add(Favorite(user=mila, product_offer=saved_offer))
    db.session.flush()

    for minute, event_type in enumerate((
        "session_started", "gift_search_started", "quiz_completed", "ai_request_sent",
        "ideas_generated", "product_viewed", "product_clicked", "marketplace_outbound_clicked",
        "product_saved",
    )):
        entity = {}
        if minute >= 5:
            entity = {"entity_type": "recommendation", "entity_id": recommendation.id}
        record_event(
            event_id=f"demo-{event_type}", event_type=event_type, user_id=mila.id,
            session_id=session.id, gift_request_id=request.id if minute else None,
            occurred_at=started_at + timedelta(minutes=minute), **entity,
        )
