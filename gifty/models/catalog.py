import sqlalchemy as sa

from ..extensions import db
from ..types import UTCDateTime, utc_now
from .common import CreatedAt, Timestamps


class Marketplace(CreatedAt, db.Model):
    __tablename__ = "marketplaces"

    id = db.Column(sa.Integer, primary_key=True)
    name = db.Column(sa.String(120), nullable=False, unique=True)
    website_url = db.Column(sa.Text, nullable=False)
    logo_url = db.Column(sa.Text)
    integration_type = db.Column(sa.String(32), nullable=False, server_default="manual")
    is_active = db.Column(sa.Boolean, nullable=False, server_default=sa.true())


class ProductCategory(db.Model):
    __tablename__ = "product_categories"
    __table_args__ = (sa.CheckConstraint("parent_id <> id", name="not_own_parent"),)

    id = db.Column(sa.Integer, primary_key=True)
    parent_id = db.Column(db.ForeignKey("product_categories.id", ondelete="SET NULL"), index=True)
    name = db.Column(sa.String(120), nullable=False)
    description = db.Column(sa.Text)
    slug = db.Column(sa.String(120), nullable=False, unique=True)

    parent = db.relationship("ProductCategory", remote_side=[id], back_populates="children")
    children = db.relationship("ProductCategory", back_populates="parent", passive_deletes=True)


class Product(Timestamps, db.Model):
    __tablename__ = "products"

    id = db.Column(sa.Integer, primary_key=True)
    category_id = db.Column(db.ForeignKey("product_categories.id", ondelete="SET NULL"), index=True)
    title = db.Column(sa.String(255), nullable=False)
    description = db.Column(sa.Text)
    brand = db.Column(sa.String(120))
    model = db.Column(sa.String(120))
    barcode = db.Column(sa.String(32), unique=True)
    image_url = db.Column(sa.Text)
    attributes = db.Column(sa.JSON(none_as_null=True))

    category = db.relationship("ProductCategory")
    offers = db.relationship("ProductOffer", back_populates="product", passive_deletes="all")


class ProductOffer(CreatedAt, db.Model):
    __tablename__ = "product_offers"
    __table_args__ = (
        sa.UniqueConstraint("marketplace_id", "external_offer_id"),
        sa.CheckConstraint("price >= 0 AND (original_price IS NULL OR original_price >= 0)", name="prices"),
        sa.CheckConstraint("stock_quantity >= 0", name="stock_quantity"),
        sa.CheckConstraint("reviews_count >= 0", name="reviews_count"),
        sa.CheckConstraint("rating BETWEEN 0 AND 5", name="rating"),
        sa.CheckConstraint("availability IN ('unknown', 'in_stock', 'out_of_stock', 'preorder')", name="availability"),
    )

    id = db.Column(sa.Integer, primary_key=True)
    product_id = db.Column(db.ForeignKey("products.id"), nullable=False, index=True)
    marketplace_id = db.Column(db.ForeignKey("marketplaces.id"), nullable=False)
    external_product_id = db.Column(sa.String(150))
    external_offer_id = db.Column(sa.String(150))
    product_url = db.Column(sa.Text, nullable=False)
    price = db.Column(sa.BigInteger, nullable=False)
    original_price = db.Column(sa.BigInteger)
    currency = db.Column(sa.String(3), nullable=False, server_default="RUB")
    availability = db.Column(sa.String(16), nullable=False, server_default="unknown")
    stock_quantity = db.Column(sa.Integer)
    rating = db.Column(sa.Numeric(3, 2))
    reviews_count = db.Column(sa.Integer)
    is_promoted = db.Column(sa.Boolean, nullable=False, server_default=sa.false())
    source = db.Column(sa.String(32), nullable=False, server_default="manual")
    last_updated_at = db.Column(UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now)

    product = db.relationship("Product", back_populates="offers")
    marketplace = db.relationship("Marketplace")
