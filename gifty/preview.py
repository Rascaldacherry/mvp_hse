import sqlalchemy as sa
from flask import Blueprint, render_template
from sqlalchemy.orm import joinedload, selectinload

from .extensions import db
from .models import GiftIdea, GiftRequest, ProductOffer, Recommendation, User
from .seed import DEMO_EMAIL, DEMO_USERNAME, is_demo_database


preview = Blueprint("preview", __name__)
PREVIEW_TABLES = {
    "users", "gift_requests", "gift_ideas", "recommendations",
    "product_offers", "products", "marketplaces",
}


@preview.app_template_filter("money")
def format_money(amount, currency):
    whole, fractional = divmod(amount, 100)
    number = f"{whole:,}".replace(",", "\u00a0")
    if fractional:
        number = f"{number},{fractional:02d}"
    unit = "₽" if currency == "RUB" else currency
    return f"{number}\u00a0{unit}"


@preview.get("/preview/")
def home():
    if not is_demo_database():
        return render_template("preview.html")
    if PREVIEW_TABLES - set(sa.inspect(db.engine).get_table_names()):
        return render_template("preview.html")

    demo_request = db.session.scalar(
        sa.select(GiftRequest)
        .join(GiftRequest.user)
        .where(User.email == DEMO_EMAIL, User.username == DEMO_USERNAME,
               GiftRequest.status == "completed")
        .options(selectinload(GiftRequest.ideas)
                 .selectinload(GiftIdea.recommendations)
                 .joinedload(Recommendation.product_offer)
                 .options(joinedload(ProductOffer.product), joinedload(ProductOffer.marketplace)))
        .order_by(GiftRequest.created_at.desc(), GiftRequest.id.desc())
        .limit(1)
    )
    if demo_request is None or not demo_request.ideas:
        return render_template("preview.html")

    first_idea = demo_request.ideas[0]
    offers = [
        recommendation for recommendation in first_idea.recommendations
        if recommendation.product_offer.source == "demo"
    ]
    snapshot = (demo_request.structured_requirements or {}).get("recipient_snapshot", {})
    return render_template(
        "preview.html", demo_request=demo_request, idea=first_idea,
        offers=offers, interests=snapshot.get("interests", []),
    )
