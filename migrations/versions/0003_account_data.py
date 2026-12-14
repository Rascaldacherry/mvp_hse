"""Account challenges and prototype workspace."""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    for name, kind in [
        ("challenge", sa.String(64)), ("challenge_until", sa.DateTime()),
        ("workspace", sa.JSON()), ("workspace_version", sa.Integer()),
    ]:
        op.add_column("users", sa.Column(name, kind))


def downgrade():
    for name in ("workspace_version", "workspace", "challenge_until", "challenge"):
        op.drop_column("users", name)
