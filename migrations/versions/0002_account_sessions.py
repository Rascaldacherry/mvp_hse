"""Profile fields and revocable sign-in sessions."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"


def upgrade():
    op.add_column("user_settings", sa.Column("age", sa.Integer()))
    op.add_column("user_settings", sa.Column("gender", sa.String(8)))
    op.add_column("user_sessions", sa.Column("token_digest", sa.String(64)))
    op.create_index("ix_session_token", "user_sessions", ["token_digest"], unique=True)


def downgrade():
    op.drop_index("ix_session_token", table_name="user_sessions")
    op.drop_column("user_sessions", "token_digest")
    op.drop_column("user_settings", "gender")
    op.drop_column("user_settings", "age")
