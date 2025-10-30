"""Rename metadata column to message_metadata in conversation_history

Revision ID: 002
Revises: 001
Create Date: 2024-10-30 10:10:00.000000

"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op  # type: ignore[attr-defined]

# revision identifiers, used by Alembic.
revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Rename metadata column to message_metadata in conversation_history table."""
    # Rename the column from metadata to message_metadata
    op.alter_column(
        "conversation_history",
        "metadata",
        new_column_name="message_metadata",
        type_=postgresql.JSON(astext_type=sa.Text()),
        nullable=True,
    )


def downgrade() -> None:
    """Revert the column rename from message_metadata back to metadata."""
    op.alter_column(
        "conversation_history",
        "message_metadata",
        new_column_name="metadata",
        type_=postgresql.JSON(astext_type=sa.Text()),
        nullable=True,
    )
