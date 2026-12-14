"""Track the timestamp of each flashcard review.

Revision ID: 0005_flashcard_review_time
Revises: 0004_document_ocr
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_flashcard_review_time"
down_revision = "0004_document_ocr"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("flashcards", sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("flashcards", "last_reviewed_at")
