"""create users and applications tables

Revision ID: 4e954b0e4457
Revises:
Create Date: 2026-12-03 11:50:37.224742

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "4e954b0e4457"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE users (
            id SERIAL PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        """
        CREATE TABLE applications (
            id SERIAL PRIMARY KEY,
            company TEXT NOT NULL,
            position TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'saved',
            user_id INTEGER NOT NULL REFERENCES users(id)
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE applications")
    op.execute("DROP TABLE users")
