"""initial empty baseline

Establishes the migration chain. Intentionally empty: Phase 0 defines no tables.
Phase 4 adds `users`, `games`, `analyses`, `api_keys`, and `mistake_profiles` on
top of this revision.

Revision ID: 4d9c619c6406
Revises:
Create Date: 2026-07-25 22:58:11.209950

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "4d9c619c6406"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
